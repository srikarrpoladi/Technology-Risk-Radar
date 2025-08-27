from sqlalchemy import create_engine
from pathlib import Path

root = Path(__file__).resolve().parents[1]
db = root / "db" / "risk.db"
schema = root / "sql" / "schema.sql"

db.parent.mkdir(parents=True, exist_ok=True)
eng = create_engine(f"sqlite:///{db}")
with open(schema, "r", encoding="utf-8") as f:
    eng.exec_driver_sql(f.read())
print("Schema ensured at", db)
