"""Configuration for Contract Automation System."""
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "contracts.db"
TEMPLATE_PATH = BASE_DIR / "CTA_Template_v2.1.docx"
OUTPUT_DIR = BASE_DIR / "generated_contracts"
OUTPUT_DIR.mkdir(exist_ok=True)

ALERT_WINDOW_DAYS = 30
DEFER_DAYS = 7
REMINDER_INTERVAL_DAYS = 7

SMTP_HOST = "smtp.pharma.com"
SMTP_PORT = 587
SMTP_USER = "alerts@pharma.com"
SMTP_PASS = "mock_password"
FROM_EMAIL = "contract-alerts@pharma.com"

APP_HOST = "0.0.0.0"
APP_PORT = 8000
BASE_URL = "http://localhost:" + str(APP_PORT)

CHECKPOINT_DB = BASE_DIR / "checkpoints.db"
