# src/data/load_to_sqlite.py
# Loads raw CSVs into SQLite and applies schema (multi-statement safe).

# Prefer SQLAlchemy if available; fall back to sqlite3
try:
    from sqlalchemy import create_engine, text
except Exception:
    create_engine = None
import sqlite3

from pathlib import Path
from src.common.config import DB_PATH, SCHEMA_SQL, RAW_DIR
import pandas as pd


def _conn():
    """
    Return an engine/connection and ensure schema is applied.
    Uses executescript() so multi-statement schema.sql works on SQLite.
    """
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

    if create_engine is not None:
        eng = create_engine(f"sqlite:///{DB_PATH}")
        # Apply schema via raw_connection().executescript
        raw = eng.raw_connection()
        try:
            with open(SCHEMA_SQL, "r") as f:
                schema_sql = f.read()
            raw.executescript(schema_sql)
            raw.commit()
        finally:
            raw.close()
        return eng

    # sqlite3 fallback
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_SQL, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    return conn


def load_table(engine_or_conn, table_name: str, csv_path: Path, chunksize: int = 100_000):
    df_iter = pd.read_csv(csv_path, chunksize=chunksize)
    for _i, chunk in enumerate(df_iter):
        chunk.to_sql(table_name, engine_or_conn, if_exists="append", index=False)


def main():
    eng = _conn()

    # Load CSVs
    load_table(eng, "vendors", RAW_DIR / "vendors.csv")
    load_table(eng, "assets", RAW_DIR / "assets.csv")
    load_table(eng, "incidents", RAW_DIR / "incidents.csv")
    load_table(eng, "advisories", RAW_DIR / "advisories.csv")

    # Sanity counts
    try:
        # SQLAlchemy path
        with eng.connect() as con:
            for t in ["vendors", "assets", "incidents", "advisories"]:
                cnt = con.exec_driver_sql(f"SELECT COUNT(*) FROM {t}").scalar()
                print(f"{t}: {cnt}")
    except AttributeError:
        # sqlite3 path
        cur = eng.cursor()
        for t in ["vendors", "assets", "incidents", "advisories"]:
            cnt = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"{t}: {cnt}")
        cur.close()


if __name__ == "__main__":
    main()
