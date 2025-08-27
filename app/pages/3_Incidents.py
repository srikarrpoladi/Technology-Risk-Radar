import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "risk.db"
st.title("Incidents")

@st.cache_data
def monthly_incidents():
    eng = create_engine(f"sqlite:///{DB_PATH}")
    df = pd.read_sql("SELECT date FROM incidents", eng)
    df["month"] = df["date"].str.slice(0,7)
    return df.groupby("month").size().reset_index(name="count")

mi = monthly_incidents()
st.line_chart(mi.set_index("month"))
