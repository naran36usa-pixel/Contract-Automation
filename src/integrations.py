"""Integration services: Console notifications, Document generation, and Salesforce stubs."""

from datetime import datetime
from pathlib import Path
import uuid

# Output directory for generated contracts
DOCS_DIR = Path(__file__).resolve().parent.parent / "generated_contracts"
DOCS_DIR.mkdir(exist_ok=True)


def send_console_email(
    to_email: str, subject: str, body_summary: str, stage: str
) -> None:
  """Outputs formatted console notification simulating SMTP/API email delivery."""
  print("\n" + "=" * 80)
  print(f"📧 [CONSOLE EMAIL DISPATCH — {stage.upper()}]")
  print(f"To: {to_email}")
  print(f"Subject: {subject}")
  print("-" * 80)
  print(body_summary)
  print("=" * 80 + "\n")


def generate_contract_document(
    contract_id: str,
    contract_type: str,
    template_name: str = "CTA_Template_v2.1",
) -> str:
  """Generates renewal document stub using specified template metadata."""
  file_name = f"{contract_id}_RENEWAL_DRAFT.txt"
  file_path = DOCS_DIR / file_name

  content = (
      f"====================================================\n"
      f"CONTRACT RENEWAL AGREEMENT (TEMPLATE: {template_name})\n"
      f"====================================================\n"
      f"Contract ID: {contract_id}\n"
      f"Contract Type: {contract_type}\n"
      f"Generated Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
      f"Status: Executed & Verified\n"
      f"====================================================\n"
  )

  with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

  return str(file_path)


def mock_salesforce_upload(contract_id: str, document_path: str) -> dict:
  """Simulates automated CRM record update and attachment upload."""
  sf_id = f"001SF{uuid.uuid4().hex[:10].upper()}"
  return {
      "salesforce_id": sf_id,
      "contract_id": contract_id,
      "upload_status": "SUCCESS",
      "timestamp": datetime.now().isoformat(),
      "attachment_path": document_path,
  }