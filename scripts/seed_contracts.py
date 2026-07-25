"""Seed script for contracts.db — 50 synthetic pharma CTA contracts."""
import sqlite3
from datetime import datetime, timedelta
import random

DB_PATH = "contracts.db"

SITES = [
    ("SITE-TX-001", "Baylor Scott & White Health", "Dr. Michael Chen", "m.chen@bswhealth.org", "sarah.johnson@pharma.com", "Sarah Johnson"),
    ("SITE-CA-002", "Stanford Medicine", "Dr. Lisa Wong", "l.wong@stanford.edu", "david.martinez@pharma.com", "David Martinez"),
    ("SITE-NY-003", "Memorial Sloan Kettering", "Dr. Robert Kim", "r.kim@mskcc.org", "emily.davis@pharma.com", "Emily Davis"),
    ("SITE-FL-004", "Moffitt Cancer Center", "Dr. Amanda White", "a.white@moffitt.org", "james.wilson@pharma.com", "James Wilson"),
    ("SITE-IL-005", "Northwestern Medicine", "Dr. Christopher Brown", "c.brown@nm.org", "linda.garcia@pharma.com", "Linda Garcia"),
    ("SITE-PA-006", "UPMC Hillman Cancer Center", "Dr. Jennifer Lee", "j.lee@upmc.edu", "tom.anderson@pharma.com", "Tom Anderson"),
    ("SITE-OH-007", "Cleveland Clinic", "Dr. David Martinez", "d.martinez@ccf.org", "raj.patel@pharma.com", "Raj Patel"),
    ("SITE-MN-008", "Mayo Clinic Rochester", "Dr. Sarah Chen", "s.chen@mayo.edu", "tom.anderson@pharma.com", "Tom Anderson"),
    ("SITE-WA-009", "Fred Hutchinson Cancer Center", "Dr. Emily Park", "e.park@fredhutch.org", "raj.patel@pharma.com", "Raj Patel"),
    ("SITE-MA-010", "Mass General Brigham", "Dr. James Wilson", "j.wilson@mgb.org", "linda.garcia@pharma.com", "Linda Garcia"),
    ("SITE-NY-011", "NYU Langone Medical Center", "Dr. Lisa Anderson", "l.anderson@nyulangone.org", "sarah.johnson@pharma.com", "Sarah Johnson"),
    ("SITE-TX-012", "UT Southwestern", "Dr. Robert Kim", "r.kim@utsouthwestern.edu", "david.martinez@pharma.com", "David Martinez"),
    ("SITE-CA-013", "UCSF Medical Center", "Dr. Amanda White", "a.white@ucsf.edu", "emily.davis@pharma.com", "Emily Davis"),
    ("SITE-FL-014", "Sylvester Comprehensive Cancer Center", "Dr. Christopher Brown", "c.brown@umiami.edu", "james.wilson@pharma.com", "James Wilson"),
    ("SITE-IL-015", "Rush University Medical Center", "Dr. Jennifer Lee", "j.lee@rush.edu", "linda.garcia@pharma.com", "Linda Garcia"),
    ("SITE-PA-016", "Penn Medicine", "Dr. David Martinez", "d.martinez@pennmedicine.upenn.edu", "tom.anderson@pharma.com", "Tom Anderson"),
    ("SITE-OH-017", "Ohio State University Wexner", "Dr. Sarah Chen", "s.chen@osumc.edu", "raj.patel@pharma.com", "Raj Patel"),
    ("SITE-MN-018", "University of Minnesota Masonic", "Dr. Emily Park", "e.park@umn.edu", "tom.anderson@pharma.com", "Tom Anderson"),
    ("SITE-WA-019", "Seattle Cancer Care Alliance", "Dr. James Wilson", "j.wilson@seattlecca.org", "raj.patel@pharma.com", "Raj Patel"),
    ("SITE-MA-020", "Dana-Farber Cancer Institute", "Dr. Lisa Anderson", "l.anderson@dfci.harvard.edu", "sarah.johnson@pharma.com", "Sarah Johnson"),
]

def generate_contracts():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    base_date = datetime(2025, 1, 1)

    for i in range(50):
        site = SITES[i % len(SITES)]
        site_id, site_name, pi_name, pi_email, manager_email, manager_name = site

        contract_id = f"CTA-2026-{i+1:04d}"
        start_date = base_date + timedelta(days=random.randint(0, 180))
        expiry_date = start_date + timedelta(days=365 + random.randint(-30, 30))

        # Make some contracts expire soon (within 30 days)
        if i < 10:
            expiry_date = datetime.now() + timedelta(days=random.randint(0, 30))
        elif i < 20:
            expiry_date = datetime.now() + timedelta(days=random.randint(31, 60))
        else:
            expiry_date = datetime.now() + timedelta(days=random.randint(61, 180))

        cursor.execute(
            """INSERT INTO contracts (
                contract_id, site_id, site_name, pi_name, pi_email, contract_type,
                original_start_date, original_expiry_date, status, defer_until,
                last_alert_sent, alert_count, manager_email, manager_name,
                template_version, document_path, renewal_contract_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                contract_id, site_id, site_name, pi_name, pi_email, "CTA",
                start_date.strftime("%Y-%m-%d"), expiry_date.strftime("%Y-%m-%d"),
                "Active", None, None, 0, manager_email, manager_name,
                "v2.1", f"/contracts/{contract_id}.pdf", None,
                datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
            )
        )

    conn.commit()
    conn.close()
    print("Seeded 50 contracts successfully.")

if __name__ == "__main__":
    generate_contracts()