from typing import Literal, TypedDict
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END

from backend.app.rag.retriever import retrieve_policies

MODEL_NAME = "qwen2.5:7b"

CategoryType = Literal[
    "Fileservice",
    "Support general",
    "Software",
    "O365",
    "Active Directory",
    "Computer-Services",
    "EOL",
]

PriorityType = Literal["P1", "P2", "P3", "P4"]

# --- Structured Output Schemas ---
class ClassificationOutput(BaseModel):
    category: CategoryType = Field(description="Exact IT support ticket category.")
    priority: PriorityType = Field(description="P1=Critical, P2=High, P3=Medium, P4=Low.")
    reasoning: str = Field(description="Brief 1-sentence reason for the category and priority.")

class TriageRecommendation(BaseModel):
    assigned_team: str = Field(description="Support team from the retrieved IT Support Policy.")
    sla_target: str = Field(description="First response and resolution SLA from the SLA Policy.")
    needs_escalation: bool = Field(description="True if P1 or affects more than 10 users.")
    action_steps: list[str] = Field(description="2-4 concrete next steps grounded in the policy.")
    summary: str = Field(description="Concise triage summary for the Service Desk.")

# --- LangGraph Shared State ---
class TicketTriageState(TypedDict):
    ticket_text: str
    category: str
    priority: str
    classification_reasoning: str
    retrieved_docs: list[dict]
    final_recommendation: dict

llm = ChatOllama(model=MODEL_NAME, temperature=0)

# --- Node 1: Classifier Agent ---
def classify_ticket(state: TicketTriageState) -> dict:
    structured_llm = llm.with_structured_output(ClassificationOutput)
    prompt = f"""You are an IT Service Desk Classifier Agent.
Classify the following employee IT support ticket into one exact category:
- Fileservice (file shares, mapped drives, folder permissions)
- O365 (Outlook, Teams, OneDrive, SharePoint, M365)
- Active Directory (password reset, locked account, MFA, security groups)
- Software (installations, licensing, app crashes, updates)
- Computer-Services (laptop/desktop hardware, monitors, printers, VPN hardware)
- EOL (End of Life device replacement, decommissioning, asset return)
- Support general (general inquiries, multi-department or unclear requests)

Assign a priority: P1 (critical outage affecting multiple teams), P2 (major degradation/dept outage), P3 (single-user issue), P4 (general inquiry/planned request).

Ticket:
{state['ticket_text']}
"""
    result: ClassificationOutput = structured_llm.invoke(prompt)
    return {
        "category": result.category,
        "priority": result.priority,
        "classification_reasoning": result.reasoning,
    }

# --- Node 2: Knowledge Agent (RAG) ---
def retrieve_knowledge(state: TicketTriageState) -> dict:
    query = f"{state['category']} {state['priority']} routing SLA policy: {state['ticket_text']}"
    docs = retrieve_policies(query, k=3)
    return {"retrieved_docs": docs}

# --- Node 3: Synthesis Agent ---
def synthesize_triage(state: TicketTriageState) -> dict:
    structured_llm = llm.with_structured_output(TriageRecommendation)
    policy_context = "\n\n---\n\n".join(
        f"}}]\n{d['content']}" for d in state["retrieved_docs"]
    )
    prompt = f"""You are the OpsPilot AI Synthesis Agent.
Using ONLY the retrieved company policies below, produce the final triage recommendation.

Ticket: {state['ticket_text']}
Classified Category: {state['category']}
Assigned Priority: {state['priority']}
Classification Reason: {state['classification_reasoning']}

Retrieved Company Policies:
{policy_context}
"""
    result: TriageRecommendation = structured_llm.invoke(prompt)
    return {"final_recommendation": result.model_dump()}

# --- Build & Compile Graph ---
def build_triage_graph():
    workflow = StateGraph(TicketTriageState)
    workflow.add_node("classifier", classify_ticket)
    workflow.add_node("knowledge_rag", retrieve_knowledge)
    workflow.add_node("synthesizer", synthesize_triage)

    workflow.add_edge(START, "classifier")
    workflow.add_edge("classifier", "knowledge_rag")
    workflow.add_edge("knowledge_rag", "synthesizer")
    workflow.add_edge("synthesizer", END)

    return workflow.compile()

triage_app = build_triage_graph()
