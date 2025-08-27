import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "risk.db"
st.title("Vendors")

@st.cache_data
def top_vendors():
    eng = create_engine(f"sqlite:///{DB_PATH}")
    q = """
    SELECT v.vendor_id, v.vendor_name, COUNT(a.asset_id) AS asset_count,
           COALESCE(AVG(a.criticality),0) AS avg_criticality,
           v.tier, v.region, v.concentration_index
    FROM vendors v
    LEFT JOIN assets a ON a.vendor_id = v.vendor_id
    GROUP BY v.vendor_id
    ORDER BY asset_count DESC
    LIMIT 25;
    """
    return pd.read_sql(text(q), eng)

tv = top_vendors()
st.dataframe(tv)

st.subheader("Concentration (Top 10)")
st.bar_chart(tv.set_index("vendor_name")["asset_count"])
