import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import create_engine
from src.common.config import DB_PATH, PROCESSED_DIR

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

def main():
    eng = create_engine(f"sqlite:///{DB_PATH}")
    assets = pd.read_sql("SELECT * FROM assets", eng)
    incidents = pd.read_sql("SELECT * FROM incidents", eng)

    # Hist: patch latency
    plt.figure()
    assets["patch_latency_days"].clip(upper=365).hist(bins=40)
    plt.title("Patch Latency (days)")
    plt.xlabel("days")
    plt.ylabel("count")
    plt.savefig(PROCESSED_DIR / "eda_patch_latency_hist.png", bbox_inches="tight")

    # Internet-facing vs exposure
    plt.figure()
    assets.boxplot(column="exposure_score", by="internet_facing")
    plt.title("Exposure by Internet Facing")
    plt.suptitle("")
    plt.xlabel("internet_facing")
    plt.ylabel("exposure_score")
    plt.savefig(PROCESSED_DIR / "eda_exposure_inet.png", bbox_inches="tight")

    # Monthly incident counts
    incidents["month"] = incidents["date"].str.slice(0,7)
    monthly = incidents.groupby("month").size().reset_index(name="count")
    plt.figure()
    plt.plot(monthly["month"], monthly["count"])
    plt.xticks(rotation=45, ha="right")
    plt.title("Monthly Incident Counts")
    plt.xlabel("month")
    plt.ylabel("count")
    plt.tight_layout()
    plt.savefig(PROCESSED_DIR / "eda_incidents_ts.png", bbox_inches="tight")

    # Simple correlation proxy
    join = incidents.merge(assets[["asset_id","patch_latency_days","exposure_score","internet_facing","criticality"]],
                           on="asset_id", how="left")
    agg = join.groupby("asset_id").agg(incidents=("incident_id","count"),
                                       patch_latency_days=("patch_latency_days","first"),
                                       exposure_score=("exposure_score","first"),
                                       internet_facing=("internet_facing","first"),
                                       criticality=("criticality","first")).reset_index()
    corr = agg[["incidents","patch_latency_days","exposure_score","internet_facing","criticality"]].corr()
    corr.to_csv(PROCESSED_DIR / "eda_correlations.csv", index=True)
    print("Saved EDA artifacts to", PROCESSED_DIR)

if __name__ == "__main__":
    main()
