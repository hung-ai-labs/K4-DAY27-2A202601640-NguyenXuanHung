"""LangGraph workflow for churn-retention actions with human approval."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from models import AuditEntry

CONFIDENCE_THRESHOLD = 0.85
HARD_POLICY_ACTIONS = {"increase_credit_limit"}
AUDIT_LOG_PATH = Path(__file__).resolve().parent / "audit_log.json"


class GraphState(TypedDict):
    customer_id: str
    proposed_action: str
    confidence_score: float
    reasoning: str
    human_decision: str | None
    edited_action: str
    reviewer_id: str
    execution_status: str


def evaluate_customer(state: GraphState) -> dict:
    """Mock the agent evaluation so the three routing paths are reproducible."""
    if state["customer_id"] == "CUST_HIGH":
        return {
            "proposed_action": "increase_credit_limit",
            "confidence_score": 0.96,
            "reasoning": "High churn probability; credit-limit changes require approval.",
        }
    if state["customer_id"] == "CUST_LOW_CONF":
        return {
            "proposed_action": "send_email",
            "confidence_score": 0.82,
            "reasoning": "Recommendation confidence is below the auto-execution threshold.",
        }
    return {
        "proposed_action": "send_email",
        "confidence_score": 0.90,
        "reasoning": "A retention email is a low-risk, high-confidence action.",
    }


def route_action(state: GraphState) -> Literal[
    "execute_low_risk_action", "execute_high_risk_action"
]:
    if state["proposed_action"] in HARD_POLICY_ACTIONS:
        return "execute_high_risk_action"
    if state["confidence_score"] >= CONFIDENCE_THRESHOLD:
        return "execute_low_risk_action"
    return "execute_high_risk_action"


def append_audit(state: GraphState, decision: str) -> None:
    entry = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        customer_id=state["customer_id"],
        agent_id="churn-risk-agent",
        action=state["proposed_action"],
        confidence=state["confidence_score"],
        reviewer_id=state.get("reviewer_id") or "system",
        decision=decision,
    )
    try:
        logs = json.loads(AUDIT_LOG_PATH.read_text(encoding="utf-8"))
        if not isinstance(logs, list):
            logs = []
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []
    logs.append(entry.model_dump())
    AUDIT_LOG_PATH.write_text(
        json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def execute_low_risk_action(state: GraphState) -> dict:
    append_audit(state, "auto_execute")
    return {"execution_status": "executed_automatically"}


def execute_high_risk_action(state: GraphState) -> dict:
    decision = state.get("human_decision")
    if decision not in {"approve", "reject", "edit"}:
        raise ValueError("A human decision is required before this node can run.")
    final_action = (
        state.get("edited_action", "").strip()
        if decision == "edit"
        else state["proposed_action"]
    )
    if decision == "edit" and not final_action:
        raise ValueError("An edited action is required for the edit decision.")
    audit_state = dict(state)
    audit_state["proposed_action"] = final_action
    append_audit(audit_state, decision)
    status = "rejected" if decision == "reject" else "executed_after_review"
    return {"proposed_action": final_action, "execution_status": status}


builder = StateGraph(GraphState)
builder.add_node("evaluate_customer", evaluate_customer)
builder.add_node("execute_low_risk_action", execute_low_risk_action)
builder.add_node("execute_high_risk_action", execute_high_risk_action)
builder.set_entry_point("evaluate_customer")
builder.add_conditional_edges(
    "evaluate_customer",
    route_action,
    {
        "execute_low_risk_action": "execute_low_risk_action",
        "execute_high_risk_action": "execute_high_risk_action",
    },
)
builder.add_edge("execute_low_risk_action", END)
builder.add_edge("execute_high_risk_action", END)

memory = MemorySaver()
graph = builder.compile(
    checkpointer=memory, interrupt_before=["execute_high_risk_action"]
)


def initial_state(customer_id: str) -> GraphState:
    return {
        "customer_id": customer_id,
        "proposed_action": "",
        "confidence_score": 0.0,
        "reasoning": "",
        "human_decision": None,
        "edited_action": "",
        "reviewer_id": "",
        "execution_status": "pending_evaluation",
    }
