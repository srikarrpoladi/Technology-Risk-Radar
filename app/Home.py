import streamlit as st
from sqlalchemy import create_engine
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "db" / "risk.db"

st.set_page_config(page_title="Tech & Cyber Risk", page_icon="🛡️", layout="wide")

st.title("🛡️ Technology & Cyber Risk Assessment (Sprint 1)")
st.write("Synthetic data • SQLite • Streamlit")

@st.cache_data
def get_kpis():
    eng = create_engine(f"sqlite:///{DB_PATH}")
    assets = pd.read_sql("SELECT COUNT(*) c FROM assets", eng).iloc[0,0]
    vendors = pd.read_sql("SELECT COUNT(*) c FROM vendors", eng).iloc[0,0]
    incidents = pd.read_sql("SELECT COUNT(*) c FROM incidents", eng).iloc[0,0]
    return assets, vendors, incidents

a, v, i = get_kpis()
k1, k2, k3 = st.columns(3)
k1.metric("Assets", f"{a:,}")
k2.metric("Vendors", f"{v:,}")
k3.metric("Incidents (hist.)", f"{i:,}")

st.markdown("Use the **pages** on the left to explore Overview, Vendors, and Incidents.")
