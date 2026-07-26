import sqlite3
from datetime import datetime, timedelta

DB_FILE = "contracts.db"

def init_db():
    conn = sqlite3.connect(DB_FILE, timeout=60.0, isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=60000;")
    
    conn.execute("DROP TABLE IF EXISTS action_log;")
    conn.execute("DROP TABLE IF EXISTS renewals;")
    conn.execute("DROP TABLE IF EXISTS contracts;")

    conn.execute("""
    CREATE TABLE contracts (
        contract_id TEXT PRIMARY KEY,
        site_id TEXT,
        site_name TEXT,
        pi_name TEXT,
        pi_email TEXT,
        contract_type TEXT,
        therapeutic_area TEXT,
        original_start_date TEXT,
        original_expiry_date TEXT,
        status TEXT,
        defer_until TEXT,
        defer_count INTEGER DEFAULT 0,
        manager_email TEXT,
        manager_name TEXT,
        budget REAL,
        template_version TEXT,
        document_path TEXT,
        renewal_contract_id TEXT,
        created_at TEXT,
        updated_at TEXT
    );
    """)

    conn.execute("""
    CREATE TABLE renewals (
        renewal_id TEXT PRIMARY KEY,
        contract_id TEXT,
        new_expiry_date TEXT,
        document_path TEXT,
        status TEXT,
        created_at TEXT
    );
    """)

    conn.execute("""
    CREATE TABLE action_log (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_id TEXT,
        action_by TEXT,
        action_type TEXT,
        details TEXT,
        action_at TEXT
    );
    """)

    seed_synthetic_data(conn)
    conn.close()
    print("Database reset and seeded with 10 precisely timed contracts.")

def seed_synthetic_data(conn):
    now = datetime.utcnow()
    
    sample_contracts = [
        # --- 4 Contracts Expiring within 30 Days (Expected in Manager Scan Queue) ---
        ("CTA-US-001", "SITE-101", "Bay Area Clinical Research", "Dr. Robert Chen", "rchen@bacr.org", "CTA", "Oncology", (now - timedelta(days=330)).strftime("%Y-%m-%d"), (now + timedelta(days=10)).strftime("%Y-%m-%d"), "EXPIRING_SOON", None, 0, "sarah.manager@pharma.com", "Sarah Jenkins", 150000.0, "v2.1", "docs/CTA_US_001.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-EU-002", "SITE-204", "Charité Berlin Trials", "Dr. Greta Weber", "g.weber@charite.de", "CTA", "Neurology", (now - timedelta(days=340)).strftime("%Y-%m-%d"), (now + timedelta(days=15)).strftime("%Y-%m-%d"), "EXPIRING_SOON", None, 0, "thomas.lead@pharma.com", "Thomas Wright", 220000.0, "v2.1", "docs/CTA_EU_002.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-APAC-003", "SITE-309", "Tokyo Oncology Institute", "Dr. Hiroshi Tanaka", "h-tanaka@toi.or.jp", "CTA", "Oncology", (now - timedelta(days=350)).strftime("%Y-%m-%d",), (now + timedelta(days=22)).strftime("%Y-%m-%d"), "EXPIRING_SOON", None, 0, "sarah.manager@pharma.com", "Sarah Jenkins", 310000.0, "v2.1", "docs/CTA_APAC_003.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-UK-005", "SITE-401", "London Imperial Hub", "Dr. Elizabeth Cole", "e.cole@imperial.co.uk", "CTA", "Cardiology", (now - timedelta(days=345)).strftime("%Y-%m-%d"), (now + timedelta(days=28)).strftime("%Y-%m-%d"), "EXPIRING_SOON", None, 0, "thomas.lead@pharma.com", "Thomas Wright", 275000.0, "v2.1", "docs/CTA_UK_005.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        
        # --- Other Contracts (Safe Windows or Different States) ---
        ("CTA-US-004", "SITE-112", "Mass General Trials", "Dr. Arthur Vance", "avance@mgh.org", "CTA", "Immunology", (now - timedelta(days=150)).strftime("%Y-%m-%d"), (now + timedelta(days=120)).strftime("%Y-%m-%d"), "ACTIVE", None, 0, "sarah.manager@pharma.com", "Sarah Jenkins", 185000.0, "v2.1", "docs/CTA_US_004.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-US-006", "SITE-118", "Texas Children's Center", "Dr. Maria Santos", "msantos@tcrc.org", "CTA", "Rare Disease", (now - timedelta(days=320)).strftime("%Y-%m-%d"), (now + timedelta(days=5)).strftime("%Y-%m-%d"), "DEFERRED", (now + timedelta(days=7)).strftime("%Y-%m-%d"), 1, "sarah.manager@pharma.com", "Sarah Jenkins", 450000.0, "v2.1", "docs/CTA_US_006.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-EU-007", "SITE-221", "Institut Gustave Roussy", "Dr. Jean Moreau", "j.moreau@igr.fr", "CTA", "Oncology", (now - timedelta(days=360)).strftime("%Y-%m-%d"), (now + timedelta(days=3)).strftime("%Y-%m-%d"), "PENDING_LEGAL_APPROVAL", None, 0, "thomas.lead@pharma.com", "Thomas Wright", 500000.0, "v2.1", "docs/CTA_EU_007.docx", "REN-CTA-EU-007", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-CAN-008", "SITE-502", "Toronto Metabolic Research", "Dr. David Wong", "dwong@tmr.ca", "CTA", "Metabolic", (now - timedelta(days=100)).strftime("%Y-%m-%d"), (now + timedelta(days=200)).strftime("%Y-%m-%d"), "ACTIVE", None, 0, "sarah.manager@pharma.com", "Sarah Jenkins", 135000.0, "v2.1", "docs/CTA_CAN_008.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-APAC-009", "SITE-605", "Melbourne Vaccine Centre", "Dr. Chloe Martin", "cmartin@mvc.org.au", "CTA", "Vaccinology", (now - timedelta(days=355)).strftime("%Y-%m-%d"), (now - timedelta(days=5)).strftime("%Y-%m-%d"), "REVIEW_REJECTED", None, 1, "thomas.lead@pharma.com", "Thomas Wright", 190000.0, "v2.1", "docs/CTA_APAC_009.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
        ("CTA-US-010", "SITE-140", "Pacific Dermatology Trials", "Dr. Samuel Green", "sgreen@pdt.org", "CTA", "Dermatology", (now - timedelta(days=80)).strftime("%Y-%m-%d"), (now + timedelta(days=280)).strftime("%Y-%m-%d"), "ACTIVE", None, 0, "sarah.manager@pharma.com", "Sarah Jenkins", 95000.0, "v2.1", "docs/CTA_US_010.docx", None, now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S"))
    ]

    conn.executemany("INSERT INTO contracts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);", sample_contracts)

if __name__ == "__main__":
    init_db()