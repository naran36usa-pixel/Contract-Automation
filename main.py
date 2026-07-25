"""FastAPI Service Engine for Contract Automation"""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel

from src.config_manager import config
from src.database import ContractDB
from src.integrations import generate_contract_document, mock_salesforce_upload
from src.workflow import run_contract_workflow

app = FastAPI(
    title="Contract Automation Engine API",
    description="Metadata-driven rule evaluation and lifecycle management API.",
    version="1.0.0",
)


# --- Request Schemas ---
class ContractWorkflowRequest(BaseModel):
  contract_id: str
  contract_type: str = "CTA"
  therapeutic_area: str = "General"
  budget: float = 0.0


class DeferRequest(BaseModel):
  contract_id: str


class RenewalApprovalRequest(BaseModel):
  renewal_id: str


class RenewalRejectionRequest(BaseModel):
  renewal_id: str
  reason: str


# --- Endpoints ---


@app.get("/")
def health_check():
  return {
      "status": "healthy",
      "service": "Contract Automation Engine",
      "timestamp": datetime.now().isoformat(),
  }


@app.get("/config/rules")
def get_metadata_rules():
  """Exposes active metadata configuration."""
  return {
      "contract_types": config.list_contract_types(),
      "raw_config": config._config,
  }


@app.post("/workflow/execute")
def execute_workflow(payload: ContractWorkflowRequest):
  """Evaluates metadata rules and executes the LangGraph workflow state machine."""
  try:
    state_input = payload.model_dump()
    result = run_contract_workflow(state_input)
    return {"status": "SUCCESS", "execution_result": result}
  except Exception as e:
    raise HTTPException(
        status_code=500, detail=f"Workflow execution error: {str(e)}"
    )


@app.get("/contracts/expiring")
def get_expiring_contracts(
    contract_type: Optional[str] = None, therapeutic_area: Optional[str] = None
):
  """Scans SQLite DB for contracts expiring within configured alert windows."""
  try:
    expiring = ContractDB.get_expiring_contracts(
        contract_type=contract_type, therapeutic_area=therapeutic_area
    )
    return {"count": len(expiring), "contracts": expiring}
  except Exception as e:
    raise HTTPException(
        status_code=500, detail=f"Error fetching expiring contracts: {str(e)}"
    )


@app.post("/contracts/defer")
def defer_contract(payload: DeferRequest):
  """Defers an expiring contract based on metadata rules."""
  try:
    ContractDB.defer_contract(payload.contract_id)
    return {
        "status": "SUCCESS",
        "message": f"Contract {payload.contract_id} deferred.",
    }
  except Exception as e:
    raise HTTPException(
        status_code=500, detail=f"Failed to defer contract: {str(e)}"
    )


@app.post("/contracts/approve-and-renew")
def approve_and_renew_contract(payload: DeferRequest):
  """Approves initial intake and creates renewal draft record + doc stub."""
  try:
    contract = ContractDB.get_contract(payload.contract_id)
    if not contract:
      raise HTTPException(
          status_code=404, detail=f"Contract {payload.contract_id} not found"
      )

    ContractDB.approve_contract(payload.contract_id)

    new_expiry = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
    doc_info = generate_renewal_document(payload.contract_id, new_expiry)

    renewal_id = ContractDB.create_renewal(
        parent_contract_id=payload.contract_id,
        new_expiry_date=new_expiry,
        document_path=doc_info["document_path"],
    )

    return {
        "status": "SUCCESS",
        "parent_contract_id": payload.contract_id,
        "renewal_id": renewal_id,
        "document_path": doc_info["document_path"],
    }
  except Exception as e:
    raise HTTPException(status_code=500, detail=f"Renewal creation error: {e}")


@app.post("/renewals/approve")
def finalize_renewal(payload: RenewalApprovalRequest):
  """Finalizes legal approval and triggers Salesforce upload stub."""
  try:
    ContractDB.approve_renewal(payload.renewal_id)
    sf_response = mock_salesforce_upload(payload.renewal_id)

    return {
        "status": "COMPLETED",
        "renewal_id": payload.renewal_id,
        "salesforce_integration": sf_response,
    }
  except Exception as e:
    raise HTTPException(
        status_code=500, detail=f"Renewal approval error: {str(e)}"
    )


@app.post("/renewals/reject")
def reject_renewal(payload: RenewalRejectionRequest):
  """Rejects renewal and sends contract back to rework queue."""
  try:
    ContractDB.reject_renewal(payload.renewal_id, payload.reason)
    return {
        "status": "REJECTED_SENT_TO_REWORK",
        "renewal_id": payload.renewal_id,
        "reason": payload.reason,
    }
  except Exception as e:
    raise HTTPException(
        status_code=500, detail=f"Renewal rejection error: {str(e)}"
    )


if __name__ == "__main__":
  import uvicorn

  uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)