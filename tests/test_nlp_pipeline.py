# tests/test_nlp_pipeline.py
import pandas as pd
from src.nlp.emerging_risks import classify_and_score

def test_nlp_scoring_smoke():
    df = classify_and_score()
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    req = {"adv_id","category","category_score","relevance_score"}
    assert req.issubset(set(df.columns))
    assert (df["category_score"].between(0,1)).all()
    assert (df["relevance_score"].between(0,1)).all()
