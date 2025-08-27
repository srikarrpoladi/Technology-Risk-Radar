# src/nlp/emerging_risks.py
import os
import re
import json
import numpy as np
import pandas as pd
from pathlib import Path

# Optional SQLAlchemy; fallback to sqlite3
try:
    from sqlalchemy import create_engine
except Exception:
    create_engine = None
import sqlite3

from transformers import pipeline
from src.common.config import DB_PATH, ARTIFACTS_DIR

ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = ARTIFACTS_DIR / "advisories_scored.csv"

CATEGORIES = [
    "Cloud zero-day",
    "Ransomware campaign",
    "Third-party breach",
    "Patch advisory",
    "Phishing uptick",
]

# Lightweight, CPU-friendly NLI model for zero-shot
# (If you prefer BART-Large-MNLI and have the RAM, swap the model name.)
ZS_MODEL = os.getenv("RISK_ZS_MODEL", "typeform/distilbert-base-uncased-mnli")

def _engine():
    if create_engine is not None:
        return create_engine(f"sqlite:///{DB_PATH}")
    return sqlite3.connect(DB_PATH)

def _read_sql(sql, conn):
    if create_engine is not None and hasattr(conn, "connect"):
        return pd.read_sql(sql, conn)
    return pd.read_sql(sql, conn)  # sqlite3 path works as well

def _load_tables(conn):
    advisories = _read_sql("SELECT * FROM advisories", conn)
    vendors = _read_sql("SELECT vendor_id, vendor_name, services, region FROM vendors", conn)
    assets = _read_sql("SELECT asset_id, tech_stack FROM assets", conn)
    return advisories, vendors, assets

def _tokenize_tech(tech_series: pd.Series) -> set:
    toks = set()
    for s in tech_series.dropna().astype(str):
        parts = re.split(r"[^A-Za-z0-9\.\+\-]+", s.lower())
        toks.update([p for p in parts if len(p) > 1])
    return toks

def _keyword_overlap_score(text: str, vendor_names: list[str], tech_tokens: set[str]) -> tuple[float, list[str], list[str]]:
    text_l = (text or "").lower()
    hit_vendors = [v for v in vendor_names if v and v.lower() in text_l]
    hits_tech = [t for t in tech_tokens if t and len(t) > 2 and t in text_l]
    # simple bounded score
    score = min(1.0, 0.5 * (len(hit_vendors) > 0) + 0.5 * (len(hits_tech) > 0) + 0.05 * max(0, len(hits_tech) - 1))
    return float(score), hit_vendors, hits_tech

def classify_and_score():
    conn = _engine()
    advisories, vendors, assets = _load_tables(conn)
    if advisories.empty:
        print("No advisories found.")
        return pd.DataFrame()

    # Build text
    df = advisories.copy()
    df["text"] = (df["headline"].fillna("") + ". " + df["body"].fillna("")).str.strip()

    # Prepare relevance context
    vendor_names = vendors["vendor_name"].dropna().tolist()
    tech_tokens = _tokenize_tech(assets["tech_stack"])

    # Zero-shot classifier
    clf = pipeline("zero-shot-classification", model=ZS_MODEL)

    rows = []
    for _, r in df.iterrows():
        text = r["text"][:1000]  # truncate for speed
        pred = clf(text, CATEGORIES, multi_label=True)
        # pred may return dict with 'labels' and 'scores'
        labels = pred["labels"]
        scores = pred["scores"]
        best_idx = int(np.argmax(scores))
        category = labels[best_idx]
        category_score = float(scores[best_idx])

        rel_score, hit_vendors, hits_tech = _keyword_overlap_score(text, vendor_names, tech_tokens)

        rows.append({
            "adv_id": int(r["adv_id"]),
            "date": r.get("date"),
            "source": r.get("source"),
            "headline": r.get("headline"),
            "body": r.get("body"),
            "category": category,
            "category_score": category_score,
            "relevance_score": rel_score,
            "impacted_vendors": ",".join(sorted(set(hit_vendors))) if hit_vendors else "",
            "impacted_tech": ",".join(sorted(set(hits_tech))) if hits_tech else "",
        })

    out = pd.DataFrame(rows).sort_values(["relevance_score", "category_score"], ascending=[False, False])
    out.to_csv(OUT_CSV, index=False)

    # write to DB (upsert)
    if create_engine is not None and hasattr(conn, "connect"):
        out.to_sql("advisories_scored", conn, if_exists="replace", index=False)
    else:
        # sqlite3
        cur = conn.cursor()
        cur.execute("DELETE FROM advisories_scored")
        conn.commit()
        out.to_sql("advisories_scored", conn, if_exists="append", index=False)
        cur.close()

    print(f"Wrote: {OUT_CSV} and SQLite table advisories_scored ({len(out)} rows)")
    return out

def main():
    classify_and_score()

if __name__ == "__main__":
    main()
