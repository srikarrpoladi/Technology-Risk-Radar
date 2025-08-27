from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "risk.db"

def test_db_exists():
    assert DB.exists(), "Database not created. Run data pipeline first."

def test_table_counts():
    eng = create_engine(f"sqlite:///{DB}")
    with eng.connect() as con:
        vendors = con.execute(text("SELECT COUNT(*) FROM vendors")).scalar()
        assets = con.execute(text("SELECT COUNT(*) FROM assets")).scalar()
        incidents = con.execute(text("SELECT COUNT(*) FROM incidents")).scalar()
    assert vendors >= 50
    assert assets >= 1000
    assert incidents >= 500, "Incidents too low; generation parameters off?"

def test_assets_columns():
    eng = create_engine(f"sqlite:///{DB}")
    df = pd.read_sql("SELECT * FROM assets LIMIT 5", eng)
    expected = {"asset_id","system_name","owner","environment","tech_stack","criticality",
                "patch_latency_days","exposure_score","internet_facing","vendor_id"}
    assert expected.issubset(df.columns)
