import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "risk.db"
st.title("Overview")

@st.cache_data
def load_assets():
    eng = create_engine(f"sqlite:///{DB_PATH}")
    return pd.read_sql("SELECT * FROM assets", eng)

df = load_assets()

left, right = st.columns([2,1])
with left:
    st.subheader("Asset Inventory Snapshot")
    st.dataframe(df.sample(min(50, len(df))))
with right:
    st.subheader("Distributions")
    st.bar_chart(df["criticality"].value_counts().sort_index())
    st.bar_chart(df["environment"].value_counts())
