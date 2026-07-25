"""Email service with metadata-aware messaging."""
from datetime import datetime


class EmailService:
    @staticmethod
    def send_alert(to_email: str, contract_id: str, site_name: str, expiry_date: str, metadata: dict = None):
        metadata = metadata or {}
        ct = metadata.get("contract_type", "CTA")
        ta = metadata.get("therapeutic_area", "")
        phase = metadata.get("phase", "")
        alert_window = metadata.get("alert_window_days", 30)
        print("=" * 60)
        print("EMAIL ALERT (Console Output)")
        print("=" * 60)
        print("To: " + to_email)
        print("Subject: Contract Renewal Required - " + contract_id)
        print("")
        print("Contract: " + contract_id)
        print("Site: " + site_name)
        print("Type: " + ct)
        print("Therapeutic Area: " + ta)
        print("Phase: " + phase)
        print("Expires: " + expiry_date)
        print("Alert Window: " + str(alert_window) + " days")
        print("")
        print("Action required: Please review and approve or defer renewal.")
        print("=" * 60)
        print("")

    @staticmethod
    def send_to_legal_summary(to_email: str, contract_id: str, metadata: dict = None):
        metadata = metadata or {}
        ct = metadata.get("contract_type", "CTA")
        ta = metadata.get("therapeutic_area", "")
        phase = metadata.get("phase", "")
        print("=" * 60)
        print("LEGAL REVIEW REQUEST - SUMMARY (Console Output)")
        print("=" * 60)
        print("To: " + to_email)
        print("Subject: Legal Review Required - " + contract_id)
        print("")
        print("Contract: " + contract_id)
        print("Type: " + ct)
        print("Therapeutic Area: " + ta)
        print("Phase: " + phase)
        print("")
        print("Please review the contract summary and approve or reject.")
        print("NOTE: The renewal contract will be generated AFTER your approval.")
        print("=" * 60)
        print("")

    @staticmethod
    def send_to_legal(to_email: str, contract_id: str, renewal_id: str, document_path: str, metadata: dict = None):
        metadata = metadata or {}
        ct = metadata.get("contract_type", "CTA")
        ta = metadata.get("therapeutic_area", "")
        print("=" * 60)
        print("LEGAL REVIEW REQUEST - DOCUMENT (Console Output)")
        print("=" * 60)
        print("To: " + to_email)
        print("Subject: Legal Review Required - " + renewal_id)
        print("")
        print("Contract: " + contract_id)
        print("Renewal: " + renewal_id)
        print("Type: " + ct)
        print("Therapeutic Area: " + ta)
        print("Document: " + document_path)
        print("")
        print("Please review and approve or reject the renewal.")
        print("=" * 60)
        print("")

    @staticmethod
    def notify_completion(to_email: str, contract_id: str, renewal_id: str):
        print("=" * 60)
        print("RENEWAL COMPLETED (Console Output)")
        print("=" * 60)
        print("To: " + to_email)
        print("Subject: Renewal Approved - " + renewal_id)
        print("")
        print("Contract: " + contract_id)
        print("Renewal: " + renewal_id)
        print("Status: Approved and uploaded to Salesforce")
        print("=" * 60)
        print("")

    @staticmethod
    def notify_rejection(to_email: str, contract_id: str, renewal_id: str):
        print("=" * 60)
        print("RENEWAL REJECTED (Console Output)")
        print("=" * 60)
        print("To: " + to_email)
        print("Subject: Renewal Rejected - " + renewal_id)
        print("")
        print("Contract: " + contract_id)
        print("Renewal: " + renewal_id)
        print("Status: Rejected by legal review")
        print("Please review and resubmit if needed.")
        print("=" * 60)
        print("")
