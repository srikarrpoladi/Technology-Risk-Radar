from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
DB_PATH = PROJECT_ROOT / "db" / "risk.db"
SCHEMA_SQL = PROJECT_ROOT / "sql" / "schema.sql"
QUERIES_SQL = PROJECT_ROOT / "sql" / "queries.sql"
MODELS_DIR = PROJECT_ROOT / "models"
ARTIFACTS_DIR = PROCESSED_DIR  # reuse processed dir for plots/csvs

# Feature windowing (relative to max incident date)
TRAIN_MONTHS = 24
VAL_MONTHS = 6
TEST_MONTHS = 6
LABEL_HORIZON_DAYS = 120  # predict incident occurrence within next 90 days

RANDOM_SEED = 42
N_ASSETS = 5000
N_VENDORS = 100
MONTHS = 36
