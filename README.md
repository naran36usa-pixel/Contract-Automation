# Contract Automation System

> Clinical site contract renewal automation with **Human-in-the-Loop (HITL) governance** using **FastAPI + LangGraph**.
>
> **Current: Milestone 1** — End-to-end workflow with HITL interrupts, document generation, and checkpointing.

## The Problem

Large pharma companies manage hundreds of clinical site contracts (CTAs) across global sites. When contracts expire, the manual renewal process is slow, error-prone, and unauditable.

## The Solution (Milestone 1)

An agentic workflow that:
1. **Monitors** contract expiration dates daily
2. **Alerts** site managers 30 days before expiry
3. **Captures** manager decision (defer 7 days or approve renewal)
4. **Generates** renewal contracts (date-only change, all clauses preserved)
5. **Routes** to legal review with HITL approval gate
6. **Uploads** approved renewals to Salesforce (stub)

## Architecture

![Architecture Diagram](architecture_diagram.png)

```
Daily Cron → FastAPI /scan → LangGraph Workflow → HITL #1 (Manager) → HITL #2 (Legal) → Salesforce Upload
```

## Tech Stack (Milestone 1)

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **API** | FastAPI + Uvicorn | HTTP endpoints for cron triggers and human actions |
| **Workflow Engine** | LangGraph v0.1.19 | State machine with native `interrupt()` for HITL |
| **State Persistence** | SQLite (`checkpoints.db`) | Survives server restarts between human actions |
| **Data** | SQLite (`contracts.db`) | Portfolio-friendly; production abstraction in Milestone 3 |
| **Documents** | python-docx + Jinja2 | Template-based contract generation |
| **Email** | Console output (portfolio) | Production: AWS SES / SendGrid (Milestone 3) |

## Workflow States

```
Active → alert_sent → [deferred | approved] → renewal_generated → review_pending → [completed | review_rejected]
```

| State | Meaning |
|-------|---------|
| `Active` | Contract in force, being monitored |
| `Deferred` | Manager chose to wait — skipped for 7 days |
| `Actioned` | Manager approved — renewal initiated |
| `Pending_Renewal` | Renewal generated, awaiting legal review |
| `Completed` | Legal approved, uploaded to Salesforce |
| `review_rejected` | Legal rejected — manager notified for revision |

## HITL Interrupts

### Interrupt #1: Manager Decision
- **Trigger**: Contract expires within 30 days
- **Action**: Console email with DEFER or APPROVE options
- **Resume**: `curl /action?contract_id=...&action=approve`
- **State**: Saved to `checkpoints.db` via `SqliteSaver`

### Interrupt #2: Legal Review
- **Trigger**: Renewal contract generated
- **Action**: Console email to legal with generated document
- **Resume**: `curl /review?renewal_id=...&action=approve`
- **Branch**: Approval → upload stub. Rejection → notify manager.

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

See [TESTING.md](TESTING.md) for complete verification steps including the **kill-and-resume checkpointing test**.

## Project Structure

```
contract_automation/
├── config.py                    # Configuration & business rules
├── database.py                  # SQLite data layer
├── email_service.py             # Email templates (console output)
├── contract_generator.py        # Word doc generation from template
├── workflow.py                  # LangGraph v0.1.19 state machine with HITL
├── main.py                      # FastAPI application
├── test_workflow.py             # Standalone test (no LangGraph needed)
├── CTA_Template_v2.1.docx       # Contract template with placeholders
├── contracts.db                 # 50 synthetic contracts
├── architecture_diagram.png     # Visual architecture reference
├── README.md                    # This file
├── TESTING.md                   # Milestone 1 verification guide
└── requirements.txt             # Python dependencies
```

## Milestone Roadmap

| Milestone | Scope | Status |
|-----------|-------|--------|
| **1** | End-to-end workflow: HITL, document generation, checkpointing | **In Progress** |
| **2** | Metadata-driven configuration, template repository | Planned |
| **3** | Production concerns: security, logging, monitoring, retries | Planned |
| **4** | Documentation polish: sequence diagrams, API docs, deployment | Planned |

## Interview Talking Points

> *"I built an agentic contract renewal system using LangGraph's native interrupt/resume for human-in-the-loop governance. The workflow has two approval gates — site manager and legal reviewer — with SQLite checkpointing so state persists between human actions, even across server restarts. FastAPI handles the stateless HTTP surface while LangGraph owns the lifecycle logic. Milestone 1 proves the core workflow; Milestones 2–4 add metadata-driven configuration, production observability, and security."*

## License

MIT — Portfolio project.
