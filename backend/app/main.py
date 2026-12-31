import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.agents.ticket_triage import triage_app
from backend.app.agents.change_management import change_app
from backend.app.mcp.incident_analytics import (
    get_overall_kpis,
    get_top_bottleneck_groups,
    get_priority_breakdown,
)

app = FastAPI(
    title="OpsPilot AI — Multi-Agent ITSM Platform",
    description="FastAPI backend exposing LangGraph Ticket Triage, Change Management RFC (HITL), and deterministic Incident Analytics.",
    version="0.1.0",
)

# Allow local React + Vite frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request Schemas ---
class TicketRequest(BaseModel):
    ticket_text: str = Field(..., min_length=5, examples=["I need Read/Write access to \\\\fileserver\\finance-reports."])


class ChangeStartRequest(BaseModel):
    scenario_id: str = Field(..., examples=["db-migration"])
    thread_id: str | None = Field(default=None, description="Optional custom thread ID for checkpointing.")


class ChangeDecisionRequest(BaseModel):
    thread_id: str
    decision: str = Field(..., pattern="^(approved|rejected)$", examples=["approved"])


# --- Health Check ---
@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "opspilot-ai-backend"}


# --- Workflow 1: Intelligent Ticket Triage ---
@app.post("/api/v1/triage", tags=["Workflow 1: Ticket Triage"])
def run_ticket_triage(payload: TicketRequest):
    try:
        result = triage_app.invoke({"ticket_text": payload.ticket_text})
        return {
            "category": result["category"],
            "priority": result["priority"],
            "classification_reasoning": result["classification_reasoning"],
            "sources": [d["source"] for d in result["retrieved_docs"]],
            "recommendation": result["final_recommendation"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Workflow 3: Change Management RFC (Human-in-the-Loop) ---
@app.post("/api/v1/change/start", tags=["Workflow 3: Change Management"])
def start_change_rfc(payload: ChangeStartRequest):
    thread_id = payload.thread_id or f"rfc-{payload.scenario_id}-{uuid.uuid4().hex[:6]}"
    config = {"configurable": {"thread_id": thread_id}}
    try:
        state = change_app.invoke(
            {"scenario_id": payload.scenario_id, "human_decision": ""},
            config=config,
        )
        snapshot = change_app.get_state(config)
        return {
            "thread_id": thread_id,
            "scenario_id": payload.scenario_id,
            "status": "WAITING_FOR_HUMAN_APPROVAL" if snapshot.next else "COMPLETED",
            "next_node": list(snapshot.next),
            "risk_assessment": state["risk_assessment"],
            "rfc_draft": state["rfc_draft"],
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/change/decide", tags=["Workflow 3: Change Management"])
def decide_change_rfc(payload: ChangeDecisionRequest):
    config = {"configurable": {"thread_id": payload.thread_id}}
    try:
        snapshot = change_app.get_state(config)
        if not snapshot.next:
            raise HTTPException(
                status_code=400,
                detail=f"No pending approval found for thread_id '{payload.thread_id}'.",
            )
        change_app.update_state(config, {"human_decision": payload.decision})
        final_state = change_app.invoke(None, config=config)
        return {
            "thread_id": payload.thread_id,
            "decision": payload.decision,
            "final_status": final_state["final_status"],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Workflow 2 & 4: Incident Analytics (Deterministic Pandas) ---
@app.get("/api/v1/analytics/kpis", tags=["Workflow 2/4: Incident Analytics"])
def analytics_kpis():
    return get_overall_kpis()


@app.get("/api/v1/analytics/bottlenecks", tags=["Workflow 2/4: Incident Analytics"])
def analytics_bottlenecks(top_n: int = 5):
    return {"bottlenecks": get_top_bottleneck_groups(top_n=top_n)}


@app.get("/api/v1/analytics/priorities", tags=["Workflow 2/4: Incident Analytics"])
def analytics_priorities():
    return {"priorities": get_priority_breakdown()}