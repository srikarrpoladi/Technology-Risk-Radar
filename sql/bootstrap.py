# sql/bootstrap.py
import sqlite3
from pathlib import Path

root = Path(__file__).resolve().parents[1]
db = root / "db" / "risk.db"
schema = root / "sql" / "schema.sql"

db.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(db)
try:
    with open(schema, "r", encoding="utf-8") as f:
        conn.executescript(f.read())   # handles multiple statements safely
    conn.commit()
    print("Schema ensured at", db)
finally:
    conn.close()
