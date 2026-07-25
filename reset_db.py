from datetime import datetime, timedelta
import os
import sqlite3

DB_PATH = "contracts.db"
CHECKPOINT_DB_PATH = "checkpoints.db"

if os.path.exists(CHECKPOINT_DB_PATH):
  try:
    os.remove(CHECKPOINT_DB_PATH)
    print(f"Cleared {CHECKPOINT_DB_PATH}")
  except PermissionError:
    print(
        f"⚠️ Could not delete {CHECKPOINT_DB_PATH} because another process"
        " (Streamlit) is using it."
    )
    print("Please stop Streamlit (Ctrl+C) and run reset_db.py again.")
    exit(1)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Reset Tables
cursor.execute("DROP TABLE IF EXISTS renewals;")
cursor.execute("DROP TABLE IF EXISTS action_log;")
cursor.execute("DROP TABLE IF EXISTS contracts;")

cursor.execute("""
CREATE TABLE contracts (
    contract_id TEXT PRIMARY KEY,
    contract_type TEXT NOT NULL,
    therapeutic_area TEXT NOT NULL,
    vendor_name TEXT NOT NULL,
    budget REAL NOT NULL,
    original_expiry_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Active',
    defer_until TEXT,
    defer_count INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
""")

cursor.execute("""
CREATE TABLE renewals (
    renewal_id TEXT PRIMARY KEY,
    contract_id TEXT NOT NULL,
    new_expiry_date TEXT NOT NULL,
    document_path TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(contract_id) REFERENCES contracts(contract_id)
);
""")

cursor.execute("""
CREATE TABLE action_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id TEXT NOT NULL,
    action_by TEXT NOT NULL,
    action_type TEXT NOT NULL,
    details TEXT,
    action_at TEXT DEFAULT CURRENT_TIMESTAMP
);
""")

# Seed 10 Dynamic CTAs and SOWs expiring over the next 5-25 days
today = datetime.now()

seed_contracts = [
    # CTAs
    (
        "CTA-2026-001",
        "CTA",
        "ONCOLOGY",
        "Global Health Research",
        250000.0,
        (today + timedelta(days=5)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "CTA-2026-002",
        "CTA",
        "CARDIOLOGY",
        "Apex Clinical Solutions",
        180000.0,
        (today + timedelta(days=8)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "CTA-2026-003",
        "CTA",
        "NEUROLOGY",
        "Synapse Labs",
        320000.0,
        (today + timedelta(days=12)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "CTA-2026-004",
        "CTA",
        "ONCOLOGY",
        "BioVanguard Trials",
        290000.0,
        (today + timedelta(days=15)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "CTA-2026-005",
        "CTA",
        "CARDIOLOGY",
        "HeartCare Research Inc",
        210000.0,
        (today + timedelta(days=22)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    # SOWs
    (
        "SOW-2026-001",
        "SOW",
        "NEUROLOGY",
        "DataMind Systems",
        95000.0,
        (today + timedelta(days=6)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "SOW-2026-002",
        "SOW",
        "ONCOLOGY",
        "BioPharma Analytics",
        150000.0,
        (today + timedelta(days=10)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "SOW-2026-003",
        "SOW",
        "CARDIOLOGY",
        "CardioTech Data Corp",
        115000.0,
        (today + timedelta(days=14)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "SOW-2026-004",
        "SOW",
        "ONCOLOGY",
        "OncoStat Partners",
        175000.0,
        (today + timedelta(days=18)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
    (
        "SOW-2026-005",
        "SOW",
        "NEUROLOGY",
        "NeuralNet Integration",
        130000.0,
        (today + timedelta(days=25)).strftime("%Y-%m-%d"),
        "Active",
        None,
        0,
    ),
]

cursor.executemany(
    """
INSERT INTO contracts (
    contract_id, contract_type, therapeutic_area, vendor_name, budget, original_expiry_date, status, defer_until, defer_count
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
""",
    seed_contracts,
)

conn.commit()
conn.close()

print(
    f"✅ Reset complete! Seeded {len(seed_contracts)} active contracts (5 CTAs,"
    " 5 SOWs)."
)