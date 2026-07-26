# 📑 Autonomous Clinical Trial Agreement (CTA) Automation Engine

A governed contract lifecycle management prototype demonstrating enterprise workflow orchestration patterns — automated expiry detection, multi-tier Human-in-the-Loop (HITL) approval gates, and audit compliance — built for life sciences clinical site contract renewals using LangGraph.

**Scope note:** This is a governed workflow orchestration engine — state machine logic, config-driven business rules, and human-in-the-loop approval gates. It does not currently include AI/LLM-based contract analysis, clause extraction, or semantic search. Those are potential future directions, not current capabilities.

---

## 🚀 Key Features

* **Proactive Expiry Detection**: Automatically scans portfolio-wide Clinical Trial Agreements (CTAs) and Confidentiality Disclosure Agreements (CDAs) against therapeutic-area-specific alert windows, configured per contract type.
* **Multi-Tier HITL Approval Gates**:
  * **Gate 1 (Site Manager Action Center)**: Handles contract deferrals, rework rejections, or renewal escalations.
  * **Gate 2 (Legal Counsel Approval Center)**: Final legal audit, clause compliance validation, and execution.
* **Config-Driven Extensibility**: Adding a new contract type (e.g., MSA, NDA) requires only a new entry in `contracts_config.yaml` — no changes to workflow, database, or routing logic.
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

## ⚙️ Configuration-Driven Design

Each contract type is defined declaratively in `config/contracts_config.yaml` — including alert windows, deferral rules, financial approval thresholds, and therapeutic-area-based legal routing:

```yaml
contract_types:
  CTA:
    template_name: "templates/CTA_Template_v2.1.docx"
    alert_window_days: 30
    default_defer_days: 7
    requires_financial_approval: true

  CDA:
    template_name: "templates/CDA_Template_v1.0.docx"
    alert_window_days: 60
    default_defer_days: 3
    requires_financial_approval: false

routing_rules:
  therapeutic_area_reviewers:
    Oncology: "oncology.legal@pharma.com"
    Cardiology: "cardiology.legal@pharma.com"
    General: "legal.team@pharma.com"
```

Adding a new contract type is a configuration change, not a code change — the workflow engine, database layer, and routing logic remain untouched.

---

## 📂 Project Structure

```text
Contract-Automation/
├── app.py                      # Streamlit Multi-Page Operations Dashboard
├── main.py                     # Core Entrypoint / Orchestrator Script
├── reset_db.py                 # Database Schema Initialization & Reset Tool
├── requirements.txt             # Python Dependencies
├── architecture_diagram.png     # System Architecture Diagram
├── config/
│   └── contracts_config.yaml    # Expiry windows & therapeutic area rules
├── scripts/
│   ├── reset.py                 # Database reset utility
│   ├── schema.sql                # Core DDL definitions
│   └── seed_contracts.py         # Synthetic CTA generator
├── src/
│   ├── __init__.py
│   ├── config_loader.py          # YAML configuration parser
│   ├── config_manager.py         # System rules & governance parameters
│   ├── contract_generator.py     # Document generation logic
│   ├── database.py               # Thread-Isolated Context-Managed DB Abstraction
│   ├── email_service.py          # Notification dispatch module
│   ├── integrations.py           # Downstream CRM/ERP sync stubs
│   └── workflow.py               # LangGraph Orchestration & State Machine Logic
└── tests/
    └── test_workflow.py          # Configuration and integration test suite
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
.\venv\Scripts\Activate.ps1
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

### Step 3: Run Tests

Verify configuration loading, rule resolution, and database connectivity:

```bash
python tests/test_workflow.py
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

## 🗺️ Roadmap

### Milestone 1 ✅
End-to-end HITL workflow, LangGraph checkpointing (verified via kill/resume test), document generation, immutable audit trail, Streamlit dashboard.

### Milestone 2 ✅
Config-driven contract type support (CTA, CDA), externalized business rules, therapeutic-area-based routing, dynamic financial approval thresholds.

### Milestone 3 (Planned)
Production hardening — structured logging, retry logic for failed notifications, error handling for malformed configs, basic monitoring/alerting on workflow failures.

---

## 📄 License

Distributed under the MIT License. See LICENSE for more information.
