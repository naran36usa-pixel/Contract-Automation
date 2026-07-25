# Milestone 1 Testing Guide

> End-to-end workflow verification for Contract Automation System.
> **Note:** This project uses LangGraph v0.1.19. HITL is implemented via `interrupt_before` at compile time, not the `interrupt()` / `Command` API introduced in later versions.

## Prerequisites

```bash
cd contract_automation
pip install -r requirements.txt
```

**Important:** This project requires Python 3.11. LangGraph 0.1.11 and its dependency chain are incompatible with Python 3.14 due to numpy compilation issues.

## Database Setup (First Run)

If `contracts.db` does not exist or needs to be rebuilt:

```bash
# Recreate schema
python -c "import sqlite3; conn = sqlite3.connect('contracts.db'); conn.executescript(open('schema.sql').read()); conn.close()"

# Seed with 50 synthetic contracts
python seed_contracts.py
```

## Test 1: Basic Server Startup

```bash
python main.py
```

Expected output:
```
LangGraph v0.1.19 workflow compiled successfully
Checkpoints stored in: .../checkpoints.db
INFO:     Started server process [pid]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Verify health:
```bash
curl http://localhost:8000/health
```

Expected:
```json
{"status":"ok","timestamp":"2026-07-11T..."}
```

---

## Test 2: Daily Scan & HITL #1

### Step 2a: Trigger scan

```bash
curl -X POST http://localhost:8000/scan
```

Expected: JSON with contracts found (typically 10), each with `"status": "alert_sent"`.

In the server console, you should see:
```
============================================================
HITL INTERRUPT #1: Waiting for manager decision
Contract: CTA-2026-0001
Site:     Baylor Scott & White Health
-
DEFER:  curl "http://localhost:8000/action?contract_id=CTA-2026-0001&action=defer"
APPROVE: curl "http://localhost:8000/action?contract_id=CTA-2026-0001&action=approve"
============================================================
```

### Step 2b: Verify workflow is interrupted

```bash
curl http://localhost:8000/workflow-status/CTA-2026-0001
```

Expected:
```json
{
  "contract_id": "CTA-2026-0001",
  "current_status": "alert_sent",
  "next_node": ["await_manager_decision"],
  "is_interrupted": true
}
```

---

## Test 3: Kill-and-Resume (The Critical Test)

This proves checkpointing works across server restarts.

### Step 3a: Confirm interrupt is active

Server console should still show the HITL INTERRUPT #1 message.

### Step 3b: Kill the server

Press `Ctrl+C` in the terminal running `python main.py`.

### Step 3c: Restart the server

```bash
python main.py
```

### Step 3d: Resume the SAME contract without restarting scan

```bash
curl "http://localhost:8000/action?contract_id=CTA-2026-0001&action=approve"
```

Expected in console:
```
Contract CTA-2026-0001 approved by manager
Generated renewal contract: .../REN-CTA-2026-0001-....docx
Renewal REN-... generated with new expiry: 2027-07-09
============================================================
HITL INTERRUPT #2: Waiting for legal review
Renewal:  REN-...
Contract: CTA-2026-0001
-
REJECT: curl "http://localhost:8000/review?renewal_id=REN-...&action=reject"
APPROVE: curl "http://localhost:8000/review?renewal_id=REN-...&action=approve"
============================================================
```

HTTP response should show a green "Renewal Approved" HTML page.

**If this works, checkpointing is verified.** The workflow survived a full server restart.

---

## Test 4: HITL #2 -- Legal Review

### Step 4a: Check workflow status

```bash
curl http://localhost:8000/workflow-status/CTA-2026-0001
```

Expected: `"is_interrupted": true`, `"next_node": ["await_reviewer_decision"]`

### Step 4b: Legal approves

```bash
curl "http://localhost:8000/review?renewal_id=REN-...&action=approve"
```

Use the actual `renewal_id` from the console output or from:
```bash
curl http://localhost:8000/contracts/CTA-2026-0001
```

Expected console:
```
Renewal REN-... uploaded to Salesforce (stub)
WORKFLOW COMPLETE for contract CTA-2026-0001
```

### Step 4c: Verify final state

```bash
curl http://localhost:8000/contracts/CTA-2026-0001
```

Expected: `"status": "Completed"`, and a linked `renewal_contract_id`.

```bash
curl http://localhost:8000/workflow-status/CTA-2026-0001
```

Expected: `"current_status": "completed"`, `"is_interrupted": false`

---

## Test 5: Defer Path

Pick a different contract (e.g., CTA-2026-0002):

```bash
curl -X POST http://localhost:8000/scan
# Wait for HITL INTERRUPT on CTA-2026-0002

curl "http://localhost:8000/action?contract_id=CTA-2026-0002&action=defer"
```

Expected console:
```
Contract CTA-2026-0002 deferred until 2026-07-18
```

Verify:
```bash
curl http://localhost:8000/contracts/CTA-2026-0002
```

Expected: `"status": "Deferred"`, `"defer_until": "2026-07-18"`

---

## Test 6: Rejection Path

Run through approve to generate a renewal, then reject:

```bash
curl -X POST http://localhost:8000/scan
# Approve CTA-2026-0003

curl "http://localhost:8000/action?contract_id=CTA-2026-0003&action=approve"
# Wait for HITL #2

curl "http://localhost:8000/review?renewal_id=REN-...&action=reject"
```

Expected console:
```
Renewal REN-... rejected. Manager notified.
```

Verify contract status:
```bash
curl http://localhost:8000/contracts/CTA-2026-0003
```

Expected: `"status": "review_rejected"`

---

## Test 7: Audit Trail

```bash
sqlite3 contracts.db "SELECT * FROM action_log WHERE contract_id = 'CTA-2026-0001' ORDER BY action_at;"
```

Expected: Multiple rows -- APPROVE (manager), RENEWAL_APPROVED (legal), and any DEFER/REJECT tests.

---

## Reset Between Tests

To reset a contract to clean state:

```bash
sqlite3 contracts.db "UPDATE contracts SET status = 'Active', defer_until = NULL, renewal_contract_id = NULL WHERE contract_id = 'CTA-2026-0001';"
sqlite3 contracts.db "DELETE FROM renewals WHERE parent_contract_id = 'CTA-2026-0001';"
sqlite3 contracts.db "DELETE FROM action_log WHERE contract_id = 'CTA-2026-0001';"
rm -f checkpoints.db  # Clear LangGraph checkpoints
```

Or run the standalone test:
```bash
python test_workflow.py
```

---

## PowerShell Notes (Windows)

On Windows PowerShell, use `curl.exe` (not `curl`, which is an alias for `Invoke-WebRequest`):

```powershell
curl.exe http://localhost:8000/health
curl.exe -X POST http://localhost:8000/scan
curl.exe "http://localhost:8000/action?contract_id=CTA-2026-0001&action=approve"
```

For SQLite commands in PowerShell, use Python one-liners or the `sqlite3` CLI directly.

---

## Success Criteria

| # | Test | Pass Criteria |
|---|------|---------------|
| 1 | Server starts | No import errors, health endpoint returns 200 |
| 2 | Scan finds contracts | Returns expiring contracts |
| 3 | HITL #1 fires | Console shows interrupt, workflow status shows `is_interrupted: true` |
| 4 | **Kill-and-resume** | Server restart + `/action` resumes from checkpoint, generates renewal |
| 5 | HITL #2 fires | Console shows legal review interrupt |
| 6 | Legal approve | Workflow completes, contract status = `Completed` |
| 7 | Defer | Contract status = `Deferred`, defer_until set |
| 8 | Reject | Manager notified, contract status = `review_rejected` |
| 9 | Audit trail | All actions logged with timestamps and actors |

**If Tests 1--9 pass, Milestone 1 is complete.**
