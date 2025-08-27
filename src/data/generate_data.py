import numpy as np
import pandas as pd
from faker import Faker
from pathlib import Path
from datetime import datetime, timedelta
from src.common.config import RAW_DIR, RANDOM_SEED, N_ASSETS, N_VENDORS, MONTHS

fake = Faker()
rng = np.random.default_rng(RANDOM_SEED)
RAW_DIR.mkdir(parents=True, exist_ok=True)

TECH_STACKS = ["Windows", "Linux", "Mainframe", "OracleDB", "Postgres", "MongoDB", "Kafka", "Spark", "Kubernetes"]
ENVIRONMENTS = ["prod", "dev", "test", "stage"]
INCIDENT_TYPES = ["ransomware", "phishing", "dos", "misconfig", "data_leak", "priv_esc"]
REGIONS = ["NA", "EMEA", "APAC", "LATAM"]
SERVICES = ["Cloud Hosting", "Payments", "Messaging", "Monitoring", "IAM", "Logging", "SaaS CRM"]

def generate_vendors(n=N_VENDORS) -> pd.DataFrame:
    # Pareto for concentration; bounded to [0,1]
    pareto_raw = rng.pareto(a=2.0, size=n)
    conc = pareto_raw / pareto_raw.sum()
    tiers = rng.choice([1,2,3], size=n, p=[0.2, 0.5, 0.3])
    df = pd.DataFrame({
        "vendor_id": range(1, n+1),
        "vendor_name": [f"{fake.company()} Ltd." for _ in range(n)],
        "tier": tiers,
        "region": rng.choice(REGIONS, size=n),
        "services": [", ".join(rng.choice(SERVICES, size=rng.integers(1,3), replace=False)) for _ in range(n)],
        "historical_incidents": rng.integers(0, 6, size=n),
        "fin_health_score": np.clip(rng.normal(0.7, 0.15, size=n), 0, 1),
        "concentration_index": conc
    })
    return df

def generate_assets(n=N_ASSETS, n_vendors=N_VENDORS) -> pd.DataFrame:
    # Heavier tail for patch latency; higher for non-prod but not always
    patch_latency = np.maximum(0, rng.lognormal(mean=3.2, sigma=0.6, size=n)).astype(int)  # ~25 to 200+ days
    exposure = np.clip(rng.normal(0.5, 0.25, size=n), 0, 1)
    criticality = rng.integers(1, 6, size=n)
    internet_facing = rng.choice([0,1], size=n, p=[0.7, 0.3])
    env = rng.choice(ENVIRONMENTS, size=n, p=[0.55, 0.2, 0.15, 0.1])

    df = pd.DataFrame({
        "asset_id": range(1, n+1),
        "system_name": [f"{fake.bs().replace(' ', '_')[:18]}_{i}" for i in range(1, n+1)],
        "owner": [fake.name() for _ in range(n)],
        "environment": env,
        "tech_stack": rng.choice(TECH_STACKS, size=n),
        "criticality": criticality,
        "patch_latency_days": patch_latency,
        "exposure_score": exposure,
        "internet_facing": internet_facing,
        "vendor_id": rng.integers(1, n_vendors+1, size=n)
    })
    return df

def generate_incidents(assets: pd.DataFrame, months=MONTHS) -> pd.DataFrame:
    # Poisson intensity influenced by patch latency, exposure, internet-facing, criticality
    start_date = datetime.today().replace(day=1) - pd.DateOffset(months=months)
    records = []
    for _, row in assets.iterrows():
        base_lambda = 0.02  # baseline monthly incident rate
        lambda_adj = (
            base_lambda +
            0.0003 * row["patch_latency_days"] +
            0.06 * row["exposure_score"] +
            (0.05 if row["internet_facing"] else 0.0) +
            0.01 * (row["criticality"] - 3)
        )
        for m in range(months):
            month_date = (start_date + pd.DateOffset(months=m)).to_pydatetime()
            n_inc = rng.poisson(lam=max(lambda_adj, 0.001))
            for _ in range(n_inc):
                sev = int(np.clip(rng.normal(3, 1.0), 1, 5))
                dwell = int(np.clip(rng.normal(10 + 5*sev, 7), 0, 90))
                cost = float(max(0, rng.lognormal(mean=10 + 0.2*sev, sigma=0.6) / 1000))  # ~$k
                records.append({
                    "asset_id": row["asset_id"],
                    "vendor_id": row["vendor_id"],
                    "date": (month_date + timedelta(days=int(rng.integers(0, 28)))).strftime("%Y-%m-%d"),
                    "type": rng.choice(INCIDENT_TYPES),
                    "severity": sev,
                    "dwell_days": dwell,
                    "cost_usd": round(cost, 2),
                    "resolved": rng.choice([0,1], p=[0.2,0.8])
                })
    df = pd.DataFrame.from_records(records)
    df.index.name = "incident_id"
    df.reset_index(inplace=True)
    df["incident_id"] = df["incident_id"] + 1
    return df

def generate_advisories(n=200) -> pd.DataFrame:
    bases = [
        "Zero-day in widely used component",
        "Ransomware campaign targets financials",
        "Cloud provider outage degrades services",
        "Critical patch released for kernel",
        "Supply chain compromise discovered",
        "Widespread phishing leveraging MFA fatigue"
    ]
    start = datetime.today() - timedelta(days=365)
    rows = []
    for i in range(n):
        d = start + timedelta(days=int(rng.integers(0, 365)))
        headline = rng.choice(bases) + f" ({fake.word()})"
        body = fake.paragraph(nb_sentences=5)
        rows.append({
            "adv_id": i+1,
            "date": d.strftime("%Y-%m-%d"),
            "source": rng.choice(["CISA","CERT","VendorBlog","Newswire"]),
            "headline": headline,
            "body": body
        })
    return pd.DataFrame(rows)

def main():
    vendors = generate_vendors()
    assets = generate_assets()
    incidents = generate_incidents(assets)
    advisories = generate_advisories()

    vendors.to_csv(RAW_DIR / "vendors.csv", index=False)
    assets.to_csv(RAW_DIR / "assets.csv", index=False)
    incidents.to_csv(RAW_DIR / "incidents.csv", index=False)
    advisories.to_csv(RAW_DIR / "advisories.csv", index=False)

    print("Generated:", {
        "vendors": vendors.shape,
        "assets": assets.shape,
        "incidents": incidents.shape,
        "advisories": advisories.shape
    })

if __name__ == "__main__":
    main()
