"""Reset script — clean start for contract automation system."""
import sqlite3
import os
import glob
from pathlib import Path
from config import DB_PATH

def main():
    print("=" * 60)
    print("CONTRACT AUTOMATION SYSTEM RESET")
    print("=" * 60)

    # 1. Reset all contract statuses to Active
    print("Resetting contract statuses to Active...")
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM contracts")
        count = cursor.fetchone()[0]
        conn.execute("UPDATE contracts SET status = 'Active', renewal_contract_id = NULL, defer_until = NULL, updated_at = datetime('now')")
        conn.execute("DELETE FROM renewals")
        conn.execute("DELETE FROM action_log")
        conn.commit()
        print("Reset " + str(count) + " contracts to Active.")
        print("Cleared renewals and action_log tables.")

    # 2. Delete generated contracts
    print("Deleting generated contracts...")
    output_dir = Path("generated_contracts")
    if output_dir.exists():
        files = list(output_dir.glob("*.docx"))
        for f in files:
            f.unlink()
        print("Deleted " + str(len(files)) + " generated documents.")
    else:
        print("No generated_contracts directory found.")

    # 3. Delete checkpoint database (if exists from old runs)
    print("Deleting old checkpoint files...")
    for ckpt in ["checkpoints.db", "checkpoints.db-journal", "checkpoints.db-wal"]:
        if os.path.exists(ckpt):
            os.remove(ckpt)
            print("Deleted " + ckpt)

    print("=" * 60)
    print("RESET COMPLETE")
    print("=" * 60)
    print("Next steps:")
    print("1. Start backend: python main.py")
    print("2. Start dashboard: streamlit run streamlit_dashboard.py")
    print("3. Trigger scan and test workflow")

if __name__ == "__main__":
    main()
