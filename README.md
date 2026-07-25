# 📑 Autonomous Clinical Trial Agreement (CTA) Automation Engine

An enterprise-grade, event-driven contract lifecycle management platform built to automate clinical site contract renewals, multi-tier Human-in-the-Loop (HITL) governance, and audit compliance for life sciences organizations.

---

## 🚀 Key Features

* **Proactive Expiry Intelligence**: Automatically scans portfolio-wide Clinical Trial Agreements (CTAs) against therapeutic-area-specific alert windows.
* **Multi-Tier HITL Approval Gates**:
  * **Gate 1 (Site Manager Action Center)**: Handles contract deferrals, rework rejections, or renewal escalations.
  * **Gate 2 (Legal Counsel Approval Center)**: Final legal audit, clause compliance validation, and execution.
* **Concurrency-Safe SQLite Architecture**: Configured with Write-Ahead Logging (`WAL` mode) and explicit busy timeouts to handle concurrent Streamlit thread writes and LangGraph checkpoint states without database lock collisions.
* **Immutable Audit Trail**: Captures every decision, timestamp, actor, and rationale across both parent contract IDs and generated renewal IDs (`REN-*`).
* **Interactive Operations Dashboard**: Full visibility into contract states, status filtering, and renewal cross-referencing.

---

## 🏗️ System Architecture & Workflow

```
[Contract DB] ──(Expiry Scan)──► [Manager HITL Gate #1]
│
┌──────────────────┼──────────────────┐
▼                  ▼                  ▼
[Defer 7 Days]    [Reject Rework]    [Manager Approve]
│
▼
[Legal HITL Gate #2]
│
┌──────────┴──────────┐
▼                     ▼
[Legal Reject]      [Execute & Complete]
```

### State Transition Matrix

| Previous Status | Trigger / Action | New Status | Logged Target ID |
| :--- | :--- | :--- | :--- |
| `Active` / `EXPIRING_SOON` | Manager Defers | `DEFERRED` | `contract_id` |
| `Active` / `EXPIRING_SOON` | Manager Rejects | `REVIEW_REJECTED` | `contract_id` |
| `Active` / `EXPIRING_SOON` | Manager Approves | `PENDING_LEGAL_APPROVAL` | `contract_id` & `REN-id` |
| `PENDING_LEGAL_APPROVAL` | Legal Rejects | `REVIEW_REJECTED` | `REN-id` |
| `PENDING_LEGAL_APPROVAL` | Legal Approves | `COMPLETED` | `REN-id` |

---

## 📂 Project Structure

```text
Contract-Automation/
├── app.py                      # Streamlit Multi-Page Operations Dashboard
├── main.py                     # Core Entrypoint / Orchestrator Script
├── reset_db.py                 # Database Schema Initialization & Reset Tool
├── requirements.txt            # Python Dependencies
├── architecture_diagram.png    # System Architecture Diagram
├── config/
│   └── contracts_config.yaml   # Expiry windows & therapeutic area rules
├── scripts/
│   ├── reset.py                # Database reset utility
│   ├── schema.sql              # Core DDL definitions
│   └── seed_contracts.py       # Synthetic CTA generator
├── src/
│   ├── __init__.py
│   ├── config_loader.py        # YAML configuration parser
│   ├── config_manager.py       # System rules & governance parameters
│   ├── contract_generator.py   # Document generation logic
│   ├── database.py             # Thread-Isolated Context-Managed DB Abstraction
│   ├── email_service.py        # Notification dispatch module
│   ├── integrations.py         # Downstream CRM/ERP sync stubs
│   └── workflow.py             # LangGraph Orchestration & State Machine Logic
└── tests/
    └── test_workflow.py        # Automated workflow test suite
```

---

## 🛠️ Setup and Installation

### 1. Prerequisites

* Python 3.10+
* Git

### 2. Environment Setup

Clone the repository and install dependencies:

```bash
git clone https://github.com/naran36usa-pixel/Contract-Automation.git
cd Contract-Automation

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows (PowerShell):
.env\Scripts\Activate.ps1
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## 🚦 Quick Start Guide

### Step 1: Initialize & Seed Database

Reset and seed the database with synthetic clinical site contracts:

```bash
python reset_db.py
```

### Step 2: Run Operations Dashboard

Launch the Streamlit interface:

```bash
streamlit run app.py
```

---

## 🛡️ Database Concurrency Architecture

To support concurrent read/write streams under high-frequency UI interactions, the database module utilizes SQLite's WAL Mode and connection-level timeouts:

```python
@contextmanager
def get_db_connection():
    conn = sqlite3.connect("contracts.db", timeout=60.0, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=60000;")
    try:
        yield conn
    finally:
        conn.close()
```

---

## 📄 License

Distributed under the MIT License. See LICENSE for more information.
