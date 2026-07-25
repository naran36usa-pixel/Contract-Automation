import sys
from pathlib import Path
import pandas as pd
import streamlit as st

# Ensure project root is in Python path
sys.path.append(str(Path(__file__).parent))

from src.config_manager import config
from src.database import get_db_connection

st.set_page_config(
    page_title="Contract Automation Dashboard", page_icon="📑", layout="wide"
)

st.title("📑 Contract Automation Operations")
st.markdown(
    "Metadata-driven rule engine and active contract execution status."
)

# Sidebar Configuration Viewer
st.sidebar.header("⚙️ Active Metadata Rules")
try:
  raw_config = config_manager._config
  st.sidebar.json(raw_config)
except Exception as e:
  st.sidebar.error(f"Failed to load metadata config: {e}")

# Layout Tabs
tab1, tab2 = st.tabs(["🚀 Process Contract", "📊 Active Contracts Tracker"])

with tab1:
  st.subheader("Simulate Contract Execution")

  col1, col2 = st.columns(2)
  with col1:
    contract_id = st.text_input("Contract ID", value="CTA-2026-001")
    contract_type = st.selectbox("Contract Type", options=["CTA", "CDA"])

  with col2:
    therapeutic_area = st.selectbox(
        "Therapeutic Area", options=["Oncology", "Cardiology", "General"]
    )
    budget = st.number_input(
        "Contract Budget ($USD)", value=150000.0, step=10000.0
    )

  if st.button("Evaluate Rules & Trigger Workflow", type="primary"):
    try:
      # Preview metadata resolution live in dashboard
      resolved_rules = config_manager.resolve_rules(
          contract_type=contract_type,
          therapeutic_area=therapeutic_area,
          budget=budget,
      )

      st.success("Metadata Rules Evaluated Successfully!")
      st.json(resolved_rules)

      if resolved_rules.get("requires_exec_approval"):
        st.warning(
            "⚠️ High-value contract threshold reached: Executive approval node"
            " will be required in LangGraph."
        )

    except Exception as e:
      st.error(f"Execution Error: {e}")

with tab2:
  st.subheader("Database Overview")
  try:
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM contracts", conn)
    conn.close()

    if df.empty:
      st.info(
          "No records found in `contracts.db`. Run `python"
          " scripts/seed_contracts.py` to populate data."
      )
    else:
      st.dataframe(df, use_container_width=True)
  except Exception as e:
    st.info(f"Database query skipped or uninitialized: {e}")