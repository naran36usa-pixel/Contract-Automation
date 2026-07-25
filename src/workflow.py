"""LangGraph HITL Workflow Engine with Interrupt Points matching Architecture Diagram."""

from datetime import datetime, timedelta
import sqlite3
from typing import Optional, TypedDict
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph
from langgraph.types import interrupt

from src.config_manager import config
from src.database import ContractDB
from src.integrations import (
    generate_contract_document,
    mock_salesforce_upload,
    send_console_email,
)


# 1. Workflow State Definition
class ContractWorkflowState(TypedDict):
  contract_id: str
  contract_type: str
  therapeutic_area: str
  budget: float
  reviewer_email: str
  template_name: str

  # Decisions & Lifecycle Tracks
  manager_action: Optional[str]  # 'approve', 'defer', 'reject'
  defer_reason: Optional[str]
  rejection_reason: Optional[str]
  review_action: Optional[str]  # 'approve', 'reject'

  # Output Artifacts
  renewal_id: Optional[str]
  document_path: Optional[str]
  salesforce_id: Optional[str]
  status: str


# 2. Automation Nodes
def fetch_contract_node(state: ContractWorkflowState) -> dict:
  c_type = state.get("contract_type", "CTA")
  ta = state.get("therapeutic_area", "General")
  template = config.get_contract_type(c_type) or {}

  return {
      "template_name": template.get("template_name", "CTA_Template_v2.1"),
      "reviewer_email": config.get_reviewer_email(ta, c_type),
      "status": "FETCHED",
  }


def send_alert_node(state: ContractWorkflowState) -> dict:
  send_console_email(
      to_email="site.manager@pharma.com",
      subject=f"ACTION REQUIRED: Manager Review for {state['contract_id']}",
      body_summary=(
          f"Contract {state['contract_id']} ({state['contract_type']}) is"
          " expiring within configured window.\nPlease submit Manager decision"
          " (Approve / Defer / Reject)."
      ),
      stage="Manager Alert (HITL #1)",
  )
  return {"status": "ALERT_SENT"}


def await_manager_node(state: ContractWorkflowState) -> dict:
  """HITL #1: Interrupts execution until Manager decision payload is received."""
  user_decision = interrupt({"message": "Awaiting Manager Decision (HITL #1)"})
  return {
      "manager_action": user_decision.get("action"),
      "defer_reason": user_decision.get("reason"),
      "rejection_reason": user_decision.get("reason"),
  }


def process_defer_node(state: ContractWorkflowState) -> dict:
  res = ContractDB.defer_contract(
      state["contract_id"], defer_days=7, max_defers=2
  )
  return {"status": res["status"]}


def process_approve_node(state: ContractWorkflowState) -> dict:
  ContractDB.approve_manager(state["contract_id"])
  return {"status": "PENDING_LEGAL_APPROVAL"}


def generate_renewal_node(state: ContractWorkflowState) -> dict:
  new_exp = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
  doc_path = generate_contract_document(
      state["contract_id"],
      state["contract_type"],
      state.get("template_name", "CTA_Template_v2.1"),
  )
  ren_id = ContractDB.create_renewal(state["contract_id"], new_exp, doc_path)
  return {
      "renewal_id": ren_id,
      "document_path": doc_path,
      "status": "RENEWAL_GENERATED",
  }


def send_for_review_node(state: ContractWorkflowState) -> dict:
  send_console_email(
      to_email=state["reviewer_email"],
      subject=(
          f"LEGAL REVIEW REQUIRED: Renewal {state.get('renewal_id')} for"
          f" {state['contract_id']}"
      ),
      body_summary=(
          f"Renewal draft {state.get('renewal_id')} generated."
          f" Document Path: {state.get('document_path')}\nPlease execute final"
          " Legal Approval or Rejection."
      ),
      stage="Legal Review Alert (HITL #2)",
  )
  return {"status": "AWAITING_LEGAL_REVIEW"}


def await_reviewer_node(state: ContractWorkflowState) -> dict:
  """HITL #2: Interrupts execution until Legal Reviewer decision payload is received."""
  legal_decision = interrupt({"message": "Awaiting Legal Reviewer (HITL #2)"})
  return {
      "review_action": legal_decision.get("action"),
      "rejection_reason": legal_decision.get("reason"),
  }


def process_review_approval_node(state: ContractWorkflowState) -> dict:
  ren_id = state.get("renewal_id")
  if ren_id:
    ContractDB.approve_renewal(ren_id)
  sf_res = mock_salesforce_upload(
      state["contract_id"], state.get("document_path", "")
  )
  ContractDB.update_contract_status(state["contract_id"], "COMPLETED")
  return {"salesforce_id": sf_res["salesforce_id"], "status": "COMPLETED"}


def process_review_rejection_node(state: ContractWorkflowState) -> dict:
  reason = state.get("rejection_reason", "Legal Rejection")
  ren_id = state.get("renewal_id")
  if ren_id:
    ContractDB.reject_renewal(ren_id, reason)
  else:
    ContractDB.reject_manager(state["contract_id"], reason)
  return {"status": "REVIEW_REJECTED"}


# 3. Dynamic Routers
def route_manager_decision(state: ContractWorkflowState) -> str:
  action = state.get("manager_action")
  if action == "defer":
    return "process_defer"
  elif action == "approve":
    return "process_approve"
  return "process_review_rejection"


def route_legal_decision(state: ContractWorkflowState) -> str:
  if state.get("review_action") == "approve":
    return "process_review_approval"
  return "process_review_rejection"


# 4. Graph Construction
builder = StateGraph(ContractWorkflowState)

# Add Nodes
builder.add_node("fetch_contract", fetch_contract_node)
builder.add_node("send_alert", send_alert_node)
builder.add_node("await_manager", await_manager_node)
builder.add_node("process_defer", process_defer_node)
builder.add_node("process_approve", process_approve_node)
builder.add_node("generate_renewal", generate_renewal_node)
builder.add_node("send_for_review", send_for_review_node)
builder.add_node("await_reviewer", await_reviewer_node)
builder.add_node("process_review_approval", process_review_approval_node)
builder.add_node("process_review_rejection", process_review_rejection_node)

# Add Edges
builder.set_entry_point("fetch_contract")
builder.add_edge("fetch_contract", "send_alert")
builder.add_edge("send_alert", "await_manager")

builder.add_conditional_edges(
    "await_manager",
    route_manager_decision,
    {
        "process_defer": "process_defer",
        "process_approve": "process_approve",
        "process_review_rejection": "process_review_rejection",
    },
)

builder.add_edge("process_defer", END)
builder.add_edge("process_approve", "generate_renewal")
builder.add_edge("generate_renewal", "send_for_review")
builder.add_edge("send_for_review", "await_reviewer")

builder.add_conditional_edges(
    "await_reviewer",
    route_legal_decision,
    {
        "process_review_approval": "process_review_approval",
        "process_review_rejection": "process_review_rejection",
    },
)

builder.add_edge("process_review_approval", END)
builder.add_edge("process_review_rejection", END)

# Persistent SQLite checkpointer
conn = sqlite3.connect("checkpoints.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)
app_workflow = builder.compile(checkpointer=checkpointer)
# Backward compatibility alias
run_contract_workflow = app_workflow