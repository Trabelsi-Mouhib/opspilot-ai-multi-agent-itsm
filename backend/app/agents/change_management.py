import json
from pathlib import Path
from typing import Literal, TypedDict
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from backend.app.rag.retriever import retrieve_policies

MODEL_NAME = "qwen2.5:7b"
BENCHMARK_DIR = Path("data/raw/change_benchmark")

llm = ChatOllama(model=MODEL_NAME, temperature=0)


# --- Helper: Load Benchmark Scenario ---
def load_scenario_data(scenario_id: str) -> dict:
    with open(BENCHMARK_DIR / "scenarios.json", "r", encoding="utf-8") as f:
        scenarios = json.load(f)
    with open(BENCHMARK_DIR / "cmdb.json", "r", encoding="utf-8") as f:
        cmdb = json.load(f)
    with open(BENCHMARK_DIR / "incidents.json", "r", encoding="utf-8") as f:
        incidents = json.load(f)

    if scenario_id not in scenarios:
        available = list(scenarios.keys())
        raise ValueError(f"Unknown scenario_id '{scenario_id}'. Available: {available}")

    return {
        "scenario": scenarios[scenario_id],
        "cmdb": cmdb.get(scenario_id, {}),
        "incidents": incidents.get(scenario_id, {}),
    }


# --- Structured Output Schemas ---
class RiskAssessment(BaseModel):
    change_type: Literal["Standard", "Normal", "Emergency"]
    risk_level: Literal["Low", "Medium", "High", "Critical"]
    impacted_services: list[str] = Field(description="Affected CIs/services from the CMDB.")
    key_risks: list[str] = Field(description="3-5 concrete operational or security risks.")
    requires_human_approval: bool = Field(description="True for Normal or Emergency changes.")


class RFCDraft(BaseModel):
    title: str
    business_justification: str
    implementation_steps: list[str]
    testing_plan: list[str]
    rollback_plan: list[str]
    rollback_trigger: str = Field(description="Explicit condition that triggers rollback.")
    estimated_rto: str = Field(description="Recovery Time Objective if rolled back.")


# --- Shared LangGraph State ---
class ChangeState(TypedDict):
    scenario_id: str
    scenario_data: dict
    policy_docs: list[dict]
    risk_assessment: dict
    rfc_draft: dict
    human_decision: str  # "approved" | "rejected" | ""
    final_status: str


# --- Node 1: Load Deterministic CMDB & Incident Data ---
def load_context(state: ChangeState) -> dict:
    data = load_scenario_data(state["scenario_id"])
    return {"scenario_data": data}


# --- Node 2: RAG Policy Retrieval ---
def fetch_change_policies(state: ChangeState) -> dict:
    docs = retrieve_policies("change management policy RFC rollback human approval", k=3)
    return {"policy_docs": docs}


# --- Node 3: Risk & Compliance Agent ---
def assess_risk(state: ChangeState) -> dict:
    structured_llm = llm.with_structured_output(RiskAssessment)
    policy_text = "\n\n".join(d["content"] for d in state["policy_docs"])
    prompt = f"""You are the OpsPilot AI Risk & Compliance Agent.
Analyze the proposed infrastructure change using the CMDB dependencies, related incidents, and company Change Management Policy.

Scenario ID: {state['scenario_id']}
Scenario Details:
{json.dumps(state['scenario_data']['scenario'], indent=2)[:2500]}

CMDB Items:
{json.dumps(state['scenario_data']['cmdb'], indent=2)[:2500]}

Related Incidents:
{json.dumps(state['scenario_data']['incidents'], indent=2)[:1500]}

Company Change Policy:
{policy_text}
"""
    result: RiskAssessment = structured_llm.invoke(prompt)
    return {"risk_assessment": result.model_dump()}


# --- Node 4: RFC Architect Agent ---
def draft_rfc(state: ChangeState) -> dict:
    structured_llm = llm.with_structured_output(RFCDraft)
    prompt = f"""You are the OpsPilot AI Solution & RFC Architect Agent.
Draft a complete Request for Change (RFC) addressing every risk identified by the Risk & Compliance Agent.
You MUST include a concrete testing plan, rollback steps, rollback trigger, and estimated RTO.

Scenario:
{json.dumps(state['scenario_data']['scenario'], indent=2)[:2000]}

Risk Assessment:
{json.dumps(state['risk_assessment'], indent=2)}
"""
    result: RFCDraft = structured_llm.invoke(prompt)
    return {"rfc_draft": result.model_dump()}


# --- Node 5: Finalize after Human Approval ---
def finalize_rfc(state: ChangeState) -> dict:
    decision = state.get("human_decision", "pending").lower()
    if decision == "approved":
        status = f"APPROVED — RFC '{state['rfc_draft'].get('title')}' cleared for scheduled execution."
    elif decision == "rejected":
        status = f"REJECTED — RFC '{state['rfc_draft'].get('title')}' sent back for revision."
    else:
        status = "PENDING_HUMAN_REVIEW"
    return {"final_status": status}


# --- Build Graph with Human-in-the-Loop Interrupt ---
def build_change_graph():
    workflow = StateGraph(ChangeState)
    workflow.add_node("load_context", load_context)
    workflow.add_node("fetch_policies", fetch_change_policies)
    workflow.add_node("risk_agent", assess_risk)
    workflow.add_node("rfc_architect", draft_rfc)
    workflow.add_node("finalize", finalize_rfc)

    workflow.add_edge(START, "load_context")
    workflow.add_edge("load_context", "fetch_policies")
    workflow.add_edge("fetch_policies", "risk_agent")
    workflow.add_edge("risk_agent", "rfc_architect")
    workflow.add_edge("rfc_architect", "finalize")
    workflow.add_edge("finalize", END)

    checkpointer = MemorySaver()
    # Pause right BEFORE finalize so a human CAB reviewer can inspect and approve/reject
    return workflow.compile(checkpointer=checkpointer, interrupt_before=["finalize"])


change_app = build_change_graph()