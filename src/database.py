"""Database Abstraction Layer for Contract Automation Engine."""

import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, List, Optional
from src.config_manager import config

DB_PATH = "contracts.db"


@contextmanager
def get_db_connection():
  """Provides a thread-safe transactional database connection with WAL mode enabled."""
  conn = sqlite3.connect(
      DB_PATH, timeout=60.0, check_same_thread=False, isolation_level=None
  )
  conn.row_factory = sqlite3.Row

  # PRAGMA settings to allow concurrent thread operations and prevent lock collisions
  conn.execute("PRAGMA journal_mode=WAL;")
  conn.execute("PRAGMA busy_timeout=60000;")

  try:
    yield conn
  finally:
    conn.close()


class ContractDB:

  @classmethod
  def get_expiring_contracts(
      cls, contract_type: str = "All", therapeutic_area: str = "All"
  ) -> List[Dict[str, Any]]:
    target_type = (
        contract_type if contract_type and contract_type != "All" else "CTA"
    )
    alert_days = config.get_alert_window_days(target_type)

    with get_db_connection() as conn:
      cursor = conn.cursor()
      # Explicitly exclude COMPLETED, PENDING_LEGAL_APPROVAL, and REVIEW_REJECTED from rescanning
      query = """
                SELECT * FROM contracts 
                WHERE status IN ('Active', 'EXPIRING_SOON')
                  AND status NOT IN ('COMPLETED', 'PENDING_LEGAL_APPROVAL', 'REVIEW_REJECTED')
                  AND (defer_until IS NULL OR defer_until <= CURRENT_DATE)
                  AND original_expiry_date <= DATE('now', '+' || ? || ' days')
            """
      params = [str(alert_days)]

      if contract_type and contract_type != "All":
        query += " AND contract_type = ?"
        params.append(contract_type)

      if therapeutic_area and therapeutic_area != "All":
        query += " AND therapeutic_area = ?"
        params.append(therapeutic_area)

      query += " ORDER BY original_expiry_date ASC"

      cursor.execute(query, params)
      rows = cursor.fetchall()
      return [dict(row) for row in rows]

  @classmethod
  def defer_contract(
      cls, contract_id: str, defer_days: int = 7, max_defers: int = 2
  ) -> Dict[str, Any]:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          "SELECT defer_count FROM contracts WHERE contract_id = ?",
          (contract_id,),
      )
      row = cursor.fetchone()

      if not row:
        return {"status": "ERROR", "message": "Contract not found"}

      current_defers = row["defer_count"] or 0
      if current_defers >= max_defers:
        return {
            "status": "DEFER_LIMIT_EXCEEDED",
            "message": f"Maximum deferral limit ({max_defers}) reached.",
        }

      cursor.execute(
          """
                UPDATE contracts 
                SET defer_until = DATE('now', '+' || ? || ' days'),
                    defer_count = defer_count + 1,
                    status = 'DEFERRED'
                WHERE contract_id = ?
            """,
          (str(defer_days), contract_id),
      )

      cls.log_action(
          contract_id,
          "MANAGER",
          "DEFER",
          f"Deferred for {defer_days} days (Count: {current_defers + 1})",
      )
      return {"status": "DEFERRED", "new_defer_count": current_defers + 1}

  @classmethod
  def approve_manager(cls, contract_id: str) -> None:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          """
                UPDATE contracts 
                SET status = 'PENDING_LEGAL_APPROVAL', defer_until = NULL 
                WHERE contract_id = ?
            """,
          (contract_id,),
      )
      cls.log_action(
          contract_id, "MANAGER", "APPROVE", "Manager approved renewal draft."
      )

  @classmethod
  def reject_manager(cls, contract_id: str, reason: str) -> None:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          "UPDATE contracts SET status = 'REVIEW_REJECTED' WHERE contract_id"
          " = ?",
          (contract_id,),
      )
      cls.log_action(
          contract_id, "MANAGER", "REJECT", f"Manager rejected: {reason}"
      )

  @classmethod
  def create_renewal(
      cls, contract_id: str, new_expiry_date: str, document_path: str
  ) -> str:
    renewal_id = f"REN-{contract_id}"
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          """
                INSERT OR REPLACE INTO renewals (renewal_id, contract_id, new_expiry_date, document_path, status)
                VALUES (?, ?, ?, ?, 'PENDING_LEGAL_APPROVAL')
            """,
          (renewal_id, contract_id, new_expiry_date, document_path),
      )
    return renewal_id

  @classmethod
  def approve_renewal(cls, renewal_id: str) -> None:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          "UPDATE renewals SET status = 'EXECUTED' WHERE renewal_id = ?",
          (renewal_id,),
      )
      cursor.execute(
          """
                UPDATE contracts 
                SET status = 'COMPLETED', original_expiry_date = (
                    SELECT new_expiry_date FROM renewals WHERE renewal_id = ?
                )
                WHERE contract_id = (
                    SELECT contract_id FROM renewals WHERE renewal_id = ?
                )
            """,
          (renewal_id, renewal_id),
      )
      cls.log_action(
          renewal_id, "LEGAL", "APPROVE", "Legal approved & executed renewal."
      )

  @classmethod
  def reject_renewal(cls, renewal_id: str, reason: str) -> None:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          "UPDATE renewals SET status = 'REJECTED' WHERE renewal_id = ?",
          (renewal_id,),
      )
      cursor.execute(
          """
                UPDATE contracts SET status = 'REVIEW_REJECTED' 
                WHERE contract_id = (SELECT contract_id FROM renewals WHERE renewal_id = ?)
            """,
          (renewal_id,),
      )
      cls.log_action(
          renewal_id, "LEGAL", "REJECT", f"Legal rejected renewal: {reason}"
      )

  @classmethod
  def update_contract_status(cls, contract_id: str, status: str) -> None:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          "UPDATE contracts SET status = ? WHERE contract_id = ?",
          (status, contract_id),
      )

  @classmethod
  def log_action(
      cls,
      contract_id: str,
      action_by: str,
      action_type: str,
      details: Optional[str] = None,
  ) -> None:
    with get_db_connection() as conn:
      cursor = conn.cursor()
      cursor.execute(
          """
                INSERT INTO action_log (contract_id, action_by, action_type, details)
                VALUES (?, ?, ?, ?)
            """,
          (contract_id, action_by, action_type, details),
      )