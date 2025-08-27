# src/sim/vendor_monte_carlo.py
# Monte Carlo concentration risk simulation with marginal vendor CVaR.

try:
    from sqlalchemy import create_engine
except Exception:
    create_engine = None
import sqlite3
import numpy as np
import pandas as pd
from src.common.config import DB_PATH
from pathlib import Path


def _engine():
    if create_engine is not None:
        return create_engine(f"sqlite:///{DB_PATH}")
    return sqlite3.connect(DB_PATH)


def _load_tables(conn):
    vendors = pd.read_sql("SELECT * FROM vendors", conn)
    assets = pd.read_sql("SELECT asset_id, vendor_id, criticality, exposure_score FROM assets", conn)
    return vendors, assets


def simulate_concentration_losses(vendors, assets, n_runs=10_000, pct_vendors_impacted=0.05, shock_severity=1.0, seed=42):
    rng = np.random.default_rng(seed)
    weights = vendors["concentration_index"].to_numpy()
    weights = weights / weights.sum()
    vendor_ids = vendors["vendor_id"].to_numpy()

    # Precompute vendor weighted exposure
    assets = assets.copy()
    assets["weighted"] = assets["exposure_score"] * (1 + assets["criticality"])
    assets_by_vendor = assets.groupby("vendor_id", as_index=True)["weighted"].sum()

    k = max(1, int(len(vendor_ids) * pct_vendors_impacted))
    losses = np.zeros(n_runs)

    for i in range(n_runs):
        shocked_idx = rng.choice(len(vendor_ids), size=k, replace=False, p=weights)
        shocked = vendor_ids[shocked_idx]
        loss = assets_by_vendor.loc[assets_by_vendor.index.isin(shocked)].sum() * shock_severity
        losses[i] = loss

    df = pd.DataFrame({"loss": losses})
    cvar = df["loss"].quantile(0.95)
    return df, float(cvar)


def marginal_vendor_cvar(vendors, assets, n_runs=2000, pct_vendors_impacted=0.05, shock_severity=1.0, seed=42):
    """
    Approximate each vendor's marginal contribution to tail risk.
    """
    rng = np.random.default_rng(seed)
    weights = vendors["concentration_index"].to_numpy()
    weights = weights / weights.sum()
    vendor_ids = vendors["vendor_id"].to_numpy()

    # Precompute vendor weighted exposure
    assets = assets.copy()
    assets["weighted"] = assets["exposure_score"] * (1 + assets["criticality"])
    assets_by_vendor = assets.groupby("vendor_id", as_index=True)["weighted"].sum()

    k = max(1, int(len(vendor_ids) * pct_vendors_impacted))
    losses_runs, shocked_sets = [], []

    for _ in range(n_runs):
        shocked_idx = rng.choice(len(vendor_ids), size=k, replace=False, p=weights)
        shocked = set(int(x) for x in vendor_ids[shocked_idx])
        shocked_sets.append(shocked)
        loss = assets_by_vendor.loc[assets_by_vendor.index.isin(shocked)].sum() * shock_severity
        losses_runs.append(float(loss))

    cutoff = np.quantile(losses_runs, 0.95)
    contrib = {int(v): 0.0 for v in vendor_ids}
    counts = {int(v): 0 for v in vendor_ids}

    for loss, shocked in zip(losses_runs, shocked_sets):
        if loss >= cutoff:
            for v in shocked:
                contrib[v] += loss
                counts[v] += 1

    rows = []
    p_shock = k / len(vendor_ids)
    for v in vendor_ids:
        c = counts[int(v)]
        avg_tail_loss_when_shocked = contrib[int(v)] / c if c > 0 else 0.0
        rows.append({
            "vendor_id": int(v),
            "p_shock": p_shock,
            "avg_tail_loss_when_shocked": avg_tail_loss_when_shocked,
            "marginal_tail_contribution": p_shock * avg_tail_loss_when_shocked
        })
    df = pd.DataFrame(rows).sort_values("marginal_tail_contribution", ascending=False)
    return df


def main():
    outdir = Path("data/processed")
    outdir.mkdir(parents=True, exist_ok=True)

    eng = _engine()
    vendors, assets = _load_tables(eng)
    dist, cvar95 = simulate_concentration_losses(vendors, assets)
    print(f"CVaR(95): {cvar95:,.2f}")

    dist.to_csv(outdir / "sim_loss_distribution.csv", index=False)
    top = marginal_vendor_cvar(vendors, assets)
    top.to_csv(outdir / "sim_vendor_marginal_cvar.csv", index=False)
    print(f"Wrote: {outdir/'sim_loss_distribution.csv'} and {outdir/'sim_vendor_marginal_cvar.csv'}")


if __name__ == "__main__":
    main()
