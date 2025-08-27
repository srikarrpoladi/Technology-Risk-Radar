import streamlit as st
import pandas as pd

from src.sim.vendor_monte_carlo import (
    _engine, _load_tables,
    simulate_concentration_losses,
    marginal_vendor_cvar,
)

st.set_page_config(page_title="Simulation", page_icon="📉", layout="wide")
st.title("Vendor Shock Simulation")

with st.sidebar:
    st.header("Scenario")
    pct = st.slider("% Vendors impacted", 1, 20, 5, step=1) / 100.0
    sev = st.slider("Shock severity (multiplier)", 0.1, 3.0, 1.0, step=0.1)
    runs = st.select_slider("Simulation runs", options=[1_000, 3_000, 5_000, 10_000, 20_000], value=10_000)
    seed = st.number_input("Random seed", min_value=0, value=42, step=1)

@st.cache_data(show_spinner=False)
def run_simulation(pct: float, sev: float, runs: int, seed: int):
    eng = _engine()
    vendors, assets = _load_tables(eng)
    dist, cvar95 = simulate_concentration_losses(
        vendors, assets,
        n_runs=runs,
        pct_vendors_impacted=pct,
        shock_severity=sev,
        seed=seed
    )
    top = marginal_vendor_cvar(
        vendors, assets,
        n_runs=min(2000, runs),
        pct_vendors_impacted=pct,
        shock_severity=sev,
        seed=seed
    )
    return dist, float(cvar95), top

dist, cvar95, top = run_simulation(pct, sev, runs, seed)

col1, col2 = st.columns([1, 2], gap="large")
with col1:
    st.metric("CVaR (95%)", f"{cvar95:,.2f}")
    st.caption("Average loss in the worst 5% of vendor-shock scenarios.")
with col2:
    st.line_chart(dist["loss"], height=220)

st.subheader("Top systemic vendors (marginal contribution to tail risk)")
st.dataframe(top.head(20), use_container_width=True)

# Exports
c1, c2 = st.columns(2)
with c1:
    st.download_button("Download loss distribution CSV",
        data=dist.to_csv(index=False).encode("utf-8"),
        file_name="sim_loss_distribution.csv",
        mime="text/csv"
    )
with c2:
    st.download_button("Download vendor marginal CVaR CSV",
        data=top.to_csv(index=False).encode("utf-8"),
        file_name="sim_vendor_marginal_cvar.csv",
        mime="text/csv"
    )
