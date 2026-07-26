import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from src.database import fetch_all_contracts, update_contract_status, log_action, create_renewal_record, get_db_connection

st.set_page_config(page_title="CTA Operations Dashboard", page_icon="📑", layout="wide")

st.title("📑 Clinical Trial Agreement (CTA) Operations Dashboard")
st.markdown("Enterprise Multi-Gate Governance: 30-Day Manager Scan, Legal Approval, Renewal Generation, and Deferral Limits.")

contracts = fetch_all_contracts()
if not contracts:
    st.warning("No contracts found. Run `python reset_db.py`.")
    st.stop()

df = pd.DataFrame(contracts)

def fetch_audit_logs():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM action_log ORDER BY action_at DESC;")
        return [dict(row) for row in cursor.fetchall()]

audit_df = pd.DataFrame(fetch_audit_logs())

# Metrics
now_str = datetime.utcnow().strftime("%Y-%m-%d")
expiring_30_days = df[
    (df["original_expiry_date"] <= (datetime.utcnow() + timedelta(days=30)).strftime("%Y-%m-%d")) & 
    (df["status"].isin(["EXPIRING_SOON", "REVIEW_REJECTED"]))
]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Contracts", len(df))
col2.metric("Scan Window (Next 30 Days)", len(expiring_30_days))
col3.metric("Pending Legal Review", len(df[df["status"] == "PENDING_LEGAL_APPROVAL"]))
col4.metric("Active / Completed Portfolio", len(df[df["status"] == "ACTIVE"]))

st.divider()

tab_manager, tab_legal, tab_portfolio, tab_audit = st.tabs([
    "👔 Gate #1: Site Manager 30-Day Scan", 
    "⚖️ Gate #2: Legal Review Queue", 
    "📋 Full Portfolio View", 
    "📜 System Audit Trail"
])

with tab_manager:
    st.subheader("Site Manager Scan: Contracts Expiring in Next 30 Days")
    st.markdown("Contracts picked up automatically by the 30-day expiry scan engine (excluding active defers).")
    
    # Filter out active defers where defer_until is still in the future
    active_mgr_df = expiring_30_days[
        expiring_30_days["defer_until"].isna() | 
        (expiring_30_days["defer_until"] <= now_str)
    ]
    
    if active_mgr_df.empty:
        st.info("No contracts currently in the 30-day manager review window.")
    else:
        st.dataframe(active_mgr_df[["contract_id", "site_name", "therapeutic_area", "original_expiry_date", "status", "defer_count", "budget"]], use_container_width=True)
        
        selected_mgr_id = st.selectbox("Select Contract for Action", active_mgr_df["contract_id"].tolist(), key="mgr_select")
        row_mgr = df[df["contract_id"] == selected_mgr_id].iloc[0]
        
        c1, c2 = st.columns([2, 1])
        with c1:
            st.markdown(f"**Site:** {row_mgr['site_name']} | **PI:** {row_mgr['pi_name']}")
            st.markdown(f"**Current Status:** `{row_mgr['status']}` | **Deferrals Used:** {row_mgr['defer_count']} / 2 max")
        with c2:
            if st.button("Approve & Send to Legal (Gate #1)", type="primary", key="btn_mgr_app"):
                renewal_id, doc_path = create_renewal_record(selected_mgr_id)
                update_contract_status(selected_mgr_id, "PENDING_LEGAL_APPROVAL", renewal_id=renewal_id)
                log_action(selected_mgr_id, row_mgr['manager_email'], "MANAGER_APPROVE", f"Manager approved. Generated renewal ID {renewal_id}.")
                st.success(f"Sent {selected_mgr_id} to Legal Review queue with Renewal ID {renewal_id}!")
                st.rerun()

            if row_mgr['defer_count'] < 2:
                if st.button("Defer 1 Week", key="btn_mgr_def"):
                    defer_date = (datetime.utcnow() + timedelta(days=7)).strftime("%Y-%m-%d")
                    update_contract_status(selected_mgr_id, "DEFERRED", defer_until=defer_date, defer_count_increment=True)
                    log_action(selected_mgr_id, row_mgr['manager_email'], "MANAGER_DEFER", f"Deferred for 1 week until {defer_date}. Count: {row_mgr['defer_count'] + 1}")
                    st.warning(f"Contract {selected_mgr_id} deferred for 7 days.")
                    st.rerun()
            else:
                st.error("Maximum 2 deferrals reached. Deferral unavailable.")

            reject_reason = st.text_input("Rejection Reason (Required for Rework)", key=f"rej_reason_{selected_mgr_id}")
            if st.button("Reject & Request Rework", key="btn_mgr_rej"):
                if not reject_reason:
                    st.error("Please provide a rejection reason.")
                else:
                    update_contract_status(selected_mgr_id, "REVIEW_REJECTED")
                    log_action(selected_mgr_id, row_mgr['manager_email'], "MANAGER_REJECT", f"Rejected for rework. Reason: {reject_reason}")
                    st.error("Contract rejected and sent to rework.")
                    st.rerun()

with tab_legal:
    st.subheader("Gate #2: Legal Counsel Approval Queue")
    legal_df = df[df["status"] == "PENDING_LEGAL_APPROVAL"]
    
    if legal_df.empty:
        st.info("No contracts currently awaiting legal review.")
    else:
        st.dataframe(legal_df[["contract_id", "site_name", "therapeutic_area", "renewal_contract_id", "status"]], use_container_width=True)
        
        selected_legal_id = st.selectbox("Select Contract for Legal Sign-off", legal_df["contract_id"].tolist(), key="legal_select")
        row_legal = df[df["contract_id"] == selected_legal_id].iloc[0]
        
        lc1, lc2 = st.columns([2, 1])
        with lc1:
            st.markdown(f"**Site:** {row_legal['site_name']}")
            st.markdown(f"**Renewal ID:** `{row_legal['renewal_contract_id']}`")
            st.markdown(f"**Document Path:** `{row_legal['document_path']}`")
        with lc2:
            if st.button("Finalize Legal Approval & Complete", type="primary", key="btn_legal_app"):
                update_contract_status(selected_legal_id, "ACTIVE")
                log_action(selected_legal_id, "legal.counsel@pharma.com", "LEGAL_APPROVE", f"Legal counsel approved renewal {row_legal['renewal_contract_id']}.")
                st.success(f"Legal approved! Contract {selected_legal_id} status updated to ACTIVE (Completed).")
                st.rerun()
            
            legal_reject_reason = st.text_input("Legal Rejection Reason", key=f"legal_rej_{selected_legal_id}")
            if st.button("Reject Legal & Send to Rework", key="btn_legal_rej"):
                if not legal_reject_reason:
                    st.error("Provide a rejection reason.")
                else:
                    update_contract_status(selected_legal_id, "REVIEW_REJECTED")
                    log_action(selected_legal_id, "legal.counsel@pharma.com", "LEGAL_REJECT", f"Legal rejection: {legal_reject_reason}")
                    st.error("Sent back to rework queue.")
                    st.rerun()

with tab_portfolio:
    st.subheader("Complete Contract Portfolio & Queue Status")
    st.dataframe(df[["contract_id", "site_name", "therapeutic_area", "original_expiry_date", "status", "renewal_contract_id", "defer_count", "budget"]], use_container_width=True)

with tab_audit:
    st.subheader("System Audit Trail & Action History")
    if audit_df.empty:
        st.info("No audit logs recorded yet.")
    else:
        st.dataframe(audit_df, use_container_width=True)