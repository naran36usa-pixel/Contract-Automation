-- Schema for contracts.db

DROP TABLE IF EXISTS action_log;
DROP TABLE IF EXISTS renewals;
DROP TABLE IF EXISTS contracts;

CREATE TABLE contracts (
    contract_id TEXT PRIMARY KEY,
    site_id TEXT NOT NULL,
    site_name TEXT NOT NULL,
    pi_name TEXT NOT NULL,
    pi_email TEXT NOT NULL,
    contract_type TEXT NOT NULL,
    original_start_date TEXT NOT NULL,
    original_expiry_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('Active', 'Deferred', 'Actioned', 'Expired', 'Pending_Renewal', 'Completed', 'review_rejected')),
    defer_until TEXT,
    last_alert_sent TEXT,
    alert_count INTEGER DEFAULT 0,
    manager_email TEXT NOT NULL,
    manager_name TEXT NOT NULL,
    template_version TEXT NOT NULL,
    document_path TEXT NOT NULL,
    renewal_contract_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE renewals (
    renewal_id TEXT PRIMARY KEY,
    parent_contract_id TEXT NOT NULL,
    new_expiry_date TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('Pending', 'Approved', 'Rejected')),
    reviewed_at TEXT,
    reviewer_email TEXT NOT NULL,
    document_path TEXT NOT NULL,
    uploaded_to_salesforce INTEGER DEFAULT 0,
    rejection_reason TEXT,
    FOREIGN KEY (parent_contract_id) REFERENCES contracts(contract_id)
);

CREATE TABLE action_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    action_by TEXT NOT NULL,
    action_at TEXT NOT NULL,
    details TEXT,
    FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
);