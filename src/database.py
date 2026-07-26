import sqlite3
from datetime import datetime, timedelta
from contextlib import contextmanager

DB_FILE = "contracts.db"

@contextmanager
def get_db_connection():
    conn = sqlite3.connect(DB_FILE, timeout=60.0, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=60000;")
    try:
        yield conn
    finally:
        conn.close()

def fetch_all_contracts():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM contracts ORDER BY original_expiry_date ASC;")
        return [dict(row) for row in cursor.fetchall()]

def fetch_contract_by_id(contract_id: str):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM contracts WHERE contract_id = ?;", (contract_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def update_contract_status(contract_id: str, status: str, defer_until: str = None, defer_count_increment: bool = False, renewal_id: str = None):
    with get_db_connection() as conn:
        if defer_until:
            increment_sql = "defer_count = defer_count + 1" if defer_count_increment else "defer_count = defer_count"
            conn.execute(
                f"UPDATE contracts SET status = ?, defer_until = ?, {increment_sql}, updated_at = CURRENT_TIMESTAMP WHERE contract_id = ?;",
                (status, defer_until, contract_id)
            )
        elif renewal_id:
            conn.execute(
                "UPDATE contracts SET status = ?, renewal_contract_id = ?, updated_at = CURRENT_TIMESTAMP WHERE contract_id = ?;",
                (status, renewal_id, contract_id)
            )
        else:
            conn.execute(
                "UPDATE contracts SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE contract_id = ?;",
                (status, contract_id)
            )

def log_action(contract_id: str, action_by: str, action_type: str, details: str):
    with get_db_connection() as conn:
        conn.execute(
            "INSERT INTO action_log (contract_id, action_by, action_type, details, action_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP);",
            (contract_id, action_by, action_type, details)
        )

def create_renewal_record(contract_id: str):
    renewal_id = f"REN-{contract_id}"
    new_expiry = (datetime.utcnow() + timedelta(days=365)).strftime("%Y-%m-%d")
    doc_path = f"docs/{renewal_id}.docx"
    with get_db_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO renewals (renewal_id, contract_id, new_expiry_date, document_path, status, created_at) VALUES (?, ?, ?, ?, 'PENDING_LEGAL', CURRENT_TIMESTAMP);",
            (renewal_id, contract_id, new_expiry, doc_path)
        )
    return renewal_id, doc_path

class ContractDB:
    @staticmethod
    def get_contract(contract_id: str):
        return fetch_contract_by_id(contract_id)

    @staticmethod
    def get_expiring_contracts():
        with get_db_connection() as conn:
            cursor = conn.cursor()
            limit_date = (datetime.utcnow() + timedelta(days=30)).strftime("%Y-%m-%d")
            cursor.execute("SELECT * FROM contracts WHERE original_expiry_date <= ? AND status IN ('EXPIRING_SOON', 'REVIEW_REJECTED');", (limit_date,))
            return [dict(row) for row in cursor.fetchall()]