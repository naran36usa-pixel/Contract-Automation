"""Contract Automation Hub — Operations Dashboard"""

from datetime import datetime
from pathlib import Path
import sys
import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).parent))

from src.config_manager import config
from src.database import ContractDB, get_db_connection
from src.workflow import app_workflow

st.set_page_config(
    page_title="Contract Automation Engine", page_icon="📑", layout="wide"
)

# Navigation Sidebar
st.sidebar.title("📑 Navigation")
page = st.sidebar.radio(
    "Select View",
    [
        "1. Summary & Queue",
        "2. Manager Expiry Scanner",
        "3. Legal Approval Center",
        "4. Audit Trail Log",
    ],
)


def run_query(query: str, params: tuple = ()):
  with get_db_connection() as conn:
    return pd.read_sql_query(query, conn, params=params)


# =========================================================
# PAGE 1: SUMMARY & QUEUE
# =========================================================
if page == "1. Summary & Queue":
  st.title("📊 Contract Summary & Queue")

  queue_query = """
        SELECT 
            c.contract_id,
            r.renewal_id,
            c.contract_type,
            c.therapeutic_area,
            c.vendor_name,
            c.budget,
            c.original_expiry_date,
            c.status,
            c.defer_until,
            c.defer_count,
            c.created_at
        FROM contracts c
        LEFT JOIN renewals r ON c.contract_id = r.contract_id
        ORDER BY c.created_at DESC
    """
  df_contracts = run_query(queue_query)

  if not df_contracts.empty:
    total_count = len(df_contracts)
    type_counts = df_contracts["contract_type"].value_counts().to_dict()
    completed_count = len(df_contracts[df_contracts["status"] == "COMPLETED"])
    pending_rework = len(
        df_contracts[df_contracts["status"] == "REVIEW_REJECTED"]
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Contracts", total_count)
    col2.metric("Executed / Completed", completed_count)
    col3.metric(
        "Active / Pending",
        total_count - completed_count,
        help=f"Type breakdown: {type_counts}",
    )
    col4.metric("Pending Rework / Rejected", pending_rework)

    st.divider()
    st.subheader("📋 Master Contract Queue")
    selected_status = st.multiselect(
        "Filter Status",
        options=df_contracts["status"].unique().tolist(),
        default=df_contracts["status"].unique().tolist(),
    )
    filtered_df = df_contracts[df_contracts["status"].isin(selected_status)]
    st.dataframe(filtered_df, use_container_width=True)
  else:
    st.info("No contracts found in database.")


# =========================================================
# PAGE 2: MANAGER EXPIRY SCANNER (HITL #1)
# =========================================================
elif page == "2. Manager Expiry Scanner":
  st.title("🔍 Manager Action Center (HITL Gate #1)")
  st.caption("Scan expiring contracts and execute Manager decisions.")

  col_filter1, col_filter2 = st.columns(2)
  with col_filter1:
    filter_type = st.selectbox(
        "Contract Type", ["All"] + config.list_contract_types()
    )
  with col_filter2:
    filter_ta = st.selectbox(
        "Therapeutic Area", ["All", "ONCOLOGY", "CARDIOLOGY", "NEUROLOGY"]
    )

  if st.button("⚡ Trigger Expiry Scan", type="primary"):
    st.session_state.scanned = ContractDB.get_expiring_contracts(
        filter_type, filter_ta
    )

  scanned = st.session_state.get("scanned", None)

  if scanned is not None:
    st.markdown(f"### Found **{len(scanned)}** Contract(s) Needing Action")

    for c in scanned:
      c_id = c["contract_id"]
      c_type = c.get("contract_type", "CTA")
      ta = c.get("therapeutic_area", "General")

      with st.expander(
          f"📄 {c_id} | {c_type} | {ta} | Expires: {c.get('original_expiry_date')}",
          expanded=True,
      ):
        st.write(f"**Current Status:** `{c.get('status')}`")
        act_col1, act_col2, act_col3 = st.columns(3)

        thread_config = {"configurable": {"thread_id": f"thread_{c_id}"}}

        # Defer Option
        with act_col1:
          if st.button(f"⏸️ Defer (1 Week)", key=f"def_{c_id}"):
            ContractDB.defer_contract(c_id)
            try:
              app_workflow.invoke(
                  {
                      "contract_id": c_id,
                      "contract_type": c_type,
                      "therapeutic_area": ta,
                      "action": "defer",
                  },
                  config=thread_config,
              )
            except Exception:
              pass

            if "scanned" in st.session_state and st.session_state.scanned:
              st.session_state.scanned = [
                  x
                  for x in st.session_state.scanned
                  if x.get("contract_id") != c_id
              ]

            st.warning(f"Contract {c_id} deferred.")
            st.rerun()

        # Manager Approval
        with act_col2:
          if st.button(f"✅ Manager Approve", key=f"app_{c_id}"):
            # 1. Update DB to PENDING_LEGAL_APPROVAL & create renewal record
            ContractDB.approve_manager(c_id)
            ContractDB.create_renewal(
                c_id, "2027-12-31", f"/docs/drafts/REN-{c_id}.pdf"
            )

            # 2. Invoke workflow engine
            try:
              app_workflow.invoke(
                  {
                      "contract_id": c_id,
                      "contract_type": c_type,
                      "therapeutic_area": ta,
                      "action": "approve",
                  },
                  config=thread_config,
              )
            except Exception:
              pass

            # 3. Drop approved item from current UI session view
            if "scanned" in st.session_state and st.session_state.scanned:
              st.session_state.scanned = [
                  x
                  for x in st.session_state.scanned
                  if x.get("contract_id") != c_id
              ]

            st.success(f"Approved {c_id}! Moved to Legal Review Center.")
            st.rerun()

        # Manager Rejection
        with act_col3:
          m_reason = st.text_input("Rejection Reason", key=f"m_reason_{c_id}")
          if st.button(f"❌ Reject (Rework)", key=f"m_rej_{c_id}"):
            if not m_reason:
              st.error("Provide a rejection reason.")
            else:
              ContractDB.reject_manager(c_id, m_reason)
              try:
                app_workflow.invoke(
                    {
                        "contract_id": c_id,
                        "contract_type": c_type,
                        "therapeutic_area": ta,
                        "action": "reject",
                        "reason": m_reason,
                    },
                    config=thread_config,
                )
              except Exception:
                pass

              if "scanned" in st.session_state and st.session_state.scanned:
                st.session_state.scanned = [
                    x
                    for x in st.session_state.scanned
                    if x.get("contract_id") != c_id
                ]

              st.error(f"Contract {c_id} rejected back to queue.")
              st.rerun()


# =========================================================
# PAGE 3: LEGAL APPROVAL CENTER (HITL #2)
# =========================================================
elif page == "3. Legal Approval Center":
  st.title("⚖️ Legal Approval Center (HITL Gate #2)")
  st.caption("Final review and Salesforce execution.")

  query = """
        SELECT 
            c.contract_id, 
            c.contract_type, 
            c.therapeutic_area, 
            c.vendor_name, 
            c.budget, 
            c.status,
            r.renewal_id,
            r.document_path
        FROM contracts c
        LEFT JOIN renewals r ON c.contract_id = r.contract_id
        WHERE c.status = 'PENDING_LEGAL_APPROVAL'
    """
  df_pending = run_query(query)

  if not df_pending.empty:
    st.dataframe(df_pending, use_container_width=True)

    selected_c_id = st.selectbox(
        "Select Contract for Legal Finalization",
        options=df_pending["contract_id"].tolist(),
    )

    selected_renewal_id = df_pending.loc[
        df_pending["contract_id"] == selected_c_id, "renewal_id"
    ].values[0]

    if selected_c_id:
      col_leg_app, col_leg_rej = st.columns(2)
      thread_config = {"configurable": {"thread_id": f"thread_{selected_c_id}"}}

      with col_leg_app:
        if st.button(
            "🚀 Legal Approve & Push to Salesforce", type="primary"
        ):
          if pd.notna(selected_renewal_id):
            ContractDB.approve_renewal(selected_renewal_id)
          else:
            ContractDB.update_contract_status(selected_c_id, "COMPLETED")

          try:
            app_workflow.invoke({"action": "approve"}, config=thread_config)
          except Exception:
            pass

          st.success(
              f"Contract {selected_c_id} Executed & Pushed to Salesforce!"
          )
          st.rerun()

      with col_leg_rej:
        l_reason = st.text_input("Legal Rejection Reason", key="l_reason")
        if st.button("❌ Legal Reject"):
          if not l_reason:
            st.error("Provide rejection reason.")
          else:
            if pd.notna(selected_renewal_id):
              ContractDB.reject_renewal(selected_renewal_id, l_reason)
            else:
              ContractDB.reject_manager(selected_c_id, l_reason)

            try:
              app_workflow.invoke(
                  {"action": "reject", "reason": l_reason}, config=thread_config
              )
            except Exception:
              pass

            st.error(f"Contract {selected_c_id} rejected back to rework.")
            st.rerun()
  else:
    st.info("No contracts currently awaiting legal approval.")


# =========================================================
# PAGE 4: AUDIT TRAIL LOG
# =========================================================
elif page == "4. Audit Trail Log":
  st.title("📜 Action Audit Logs")
  df_logs = run_query("SELECT * FROM action_log ORDER BY action_at DESC")
  if not df_logs.empty:
    st.dataframe(df_logs, use_container_width=True)
  else:
    st.info("No logs recorded.")