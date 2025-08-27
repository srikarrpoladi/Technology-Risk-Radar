# app/pages/6_Emerging_Risks.py
import streamlit as st
import pandas as pd
from pathlib import Path
from src.common.config import ARTIFACTS_DIR
# Optional SQLAlchemy fallback
try:
    from sqlalchemy import create_engine
except Exception:
    create_engine = None
import sqlite3
from src.common.config import DB_PATH

st.set_page_config(page_title="Emerging Risks", page_icon="🛰️", layout="wide")
st.title("Emerging Risks")

def _engine():
    if create_engine is not None:
        return create_engine(f"sqlite:///{DB_PATH}")
    return sqlite3.connect(DB_PATH)

@st.cache_data(show_spinner=False)
def load_advisories_scored():
    csv_path = ARTIFACTS_DIR / "advisories_scored.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        # fallback read from DB
        eng = _engine()
        df = pd.read_sql("SELECT * FROM advisories_scored", eng)
    # tidy types
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df

df = load_advisories_scored()
if df.empty:
    st.warning("No scored advisories found. Run: `make nlp`")
    st.stop()

# ---- Filters ----
left, right = st.columns([2, 3])
with left:
    cats = sorted(df["category"].dropna().unique().tolist())
    selected_cats = st.multiselect("Categories", cats, default=cats)
with right:
    min_rel = st.slider("Min relevance score", 0.0, 1.0, 0.3, 0.05)
    min_prob = st.slider("Min category score", 0.0, 1.0, 0.5, 0.05)

mask = (
    df["category"].isin(selected_cats)
    & (df["relevance_score"] >= min_rel)
    & (df["category_score"] >= min_prob)
)
view = df.loc[mask].sort_values(["date", "relevance_score", "category_score"], ascending=[False, False, False])

st.caption(f"{len(view)} advisories match the filters")
st.dataframe(
    view[["date", "source", "category", "relevance_score", "category_score", "headline", "impacted_vendors", "impacted_tech"]],
    use_container_width=True, hide_index=True
)

# ---- Watchlist ----
st.subheader("Watchlist")
if "watchlist" not in st.session_state:
    st.session_state["watchlist"] = []

def add_to_watchlist(row):
    item = {
        "adv_id": int(row["adv_id"]),
        "date": str(row.get("date")),
        "headline": str(row.get("headline")),
        "category": str(row.get("category")),
        "relevance_score": float(row.get("relevance_score", 0.0)),
        "impacted_vendors": str(row.get("impacted_vendors", "")),
    }
    if item not in st.session_state["watchlist"]:
        st.session_state["watchlist"].append(item)

with st.expander("Add selected rows to watchlist"):
    selection = st.multiselect(
        "Select advisories by ID",
        options=view["adv_id"].tolist(),
    )
    if st.button("Add to Watchlist"):
        for aid in selection:
            add_to_watchlist(view.loc[view["adv_id"] == aid].iloc[0])
        st.success(f"Added {len(selection)} items.")

if st.session_state["watchlist"]:
    wdf = pd.DataFrame(st.session_state["watchlist"]).sort_values(["relevance_score"], ascending=False)
    st.dataframe(wdf, use_container_width=True, hide_index=True)
    # Link into Vendors page: pass a query param for client-side filtering
    impacted = ",".join(sorted(set(",".join(wdf["impacted_vendors"].fillna("")).split(","))))
    st.caption("Impacted vendors (from watchlist): " + (impacted or "—"))
    st.link_button("Open Vendors page (filter manually)", url="?page=Vendors")
else:
    st.info("No watchlist items yet.")
