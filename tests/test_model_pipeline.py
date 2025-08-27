from pathlib import Path
import pandas as pd
from src.models.feature_pipeline import build_datasets, FEATURE_COLS
from src.common.config import ARTIFACTS_DIR

def test_features_exist():
    data = build_datasets()
    for k in ("train","val","test"):
        assert k in data
        df = data[k]
        for col in FEATURE_COLS + ["y","asset_id"]:
            assert col in df.columns
        assert len(df) > 100

def test_metrics_written_after_train():
    p = ARTIFACTS_DIR / "model_metrics.csv"
    assert p.exists(), "Run `make train` first"
    df = pd.read_csv(p)
    assert {"split","auc","ap","brier"}.issubset(df.columns)
