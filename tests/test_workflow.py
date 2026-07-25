"""Standalone test script — simulates the full workflow without LangGraph installed.
Run this to verify database, email, and contract generation logic."""
from datetime import datetime, timedelta
from database import ContractDB
from email_service import EmailService
from contract_generator import ContractGenerator
import sqlite3
from config import DB_PATH

def simulate_workflow():
    print("=" * 70)
    print("CONTRACT AUTOMATION — STANDALONE WORKFLOW TEST")
    print("=" * 70)

    # Step 1: Daily scan
    print("\n[1] DAILY SCAN — Finding expiring contracts...")
    contracts = ContractDB.get_expiring_contracts()
    print("    Found: " + str(len(contracts)) + " contracts expiring within 30 days")

    if not contracts:
        print("    No action needed today.")
        return

    test_contract = contracts[0]
    print("    Processing: " + test_contract["contract_id"] + " (" + test_contract["site_name"] + ")")

    # Step 2: Send alert
    print("\n[2] SEND ALERT — Email to site manager...")
    EmailService.send_manager_alert(test_contract)

    # Step 3: Simulate manager APPROVE
    print("\n[3] MANAGER DECISION — Simulating APPROVE...")
    ContractDB.approve_contract(test_contract["contract_id"])
    print("    Status updated to: Actioned")

    # Step 4: Generate renewal
    print("\n[4] GENERATE RENEWAL — Creating new contract document...")
    current_expiry = datetime.strptime(test_contract["original_expiry_date"], "%Y-%m-%d")
    new_expiry = (current_expiry + timedelta(days=365)).strftime("%Y-%m-%d")
    doc_path = ContractGenerator.generate_renewal(test_contract, new_expiry)

    # Step 5: Create renewal record
    print("\n[5] CREATE RENEWAL RECORD — In database...")
    renewal_id = ContractDB.create_renewal(
        test_contract["contract_id"], new_expiry, doc_path, "legal.team@pharma.com"
    )
    print("    Renewal ID: " + renewal_id)

    # Step 6: Send for legal review
    print("\n[6] LEGAL REVIEW — Email to legal team...")
    EmailService.send_reviewer_notification(
        test_contract["contract_id"], test_contract["site_name"],
        renewal_id, new_expiry, "legal.team@pharma.com", doc_path
    )

    # Step 7: Simulate legal APPROVE
    print("\n[7] LEGAL APPROVAL — Simulating APPROVE...")
    ContractDB.approve_renewal(renewal_id)
    print("    Renewal approved and uploaded to Salesforce (stub)")

    # Step 8: Verify final state
    print("\n[8] FINAL STATE VERIFICATION...")
    final_contract = ContractDB.get_contract(test_contract["contract_id"])
    final_renewal = ContractDB.get_renewal(renewal_id)

    print("    Contract status: " + final_contract["status"])
    print("    Renewal status: " + final_renewal["review_status"])
    print("    Uploaded to Salesforce: " + str(bool(final_renewal["uploaded_to_salesforce"])))

    # Step 9: Show action log
    print("\n[9] ACTION LOG — Full audit trail:")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    logs = conn.execute(
        "SELECT * FROM action_log WHERE contract_id = ? ORDER BY action_at",
        (test_contract["contract_id"],)
    ).fetchall()
    for log in logs:
        print("    " + log["action_at"] + " | " + log["action_type"] + " | " + log["action_by"] + " | " + log["details"])
    conn.close()

    print("\n" + "=" * 70)
    print("WORKFLOW TEST COMPLETE")
    print("=" * 70)

    # Cleanup — reset for next test
    print("\n[CLEANUP] Resetting test contract to Active...")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE contracts SET status = 'Active', defer_until = NULL, renewal_contract_id = NULL WHERE contract_id = ?", 
                 (test_contract["contract_id"],))
    conn.execute("DELETE FROM renewals WHERE parent_contract_id = ?", (test_contract["contract_id"],))
    conn.execute("DELETE FROM action_log WHERE contract_id = ?", (test_contract["contract_id"],))
    conn.commit()
    conn.close()
    print("    Reset complete.")

if __name__ == "__main__":
    simulate_workflow()
