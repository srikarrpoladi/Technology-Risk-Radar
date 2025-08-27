# -------- Makefile (root) --------
SHELL := /bin/bash
export PYTHONPATH := $(shell pwd)
PY := python

.PHONY: install setup data eda app test train score shap sim nlp report all clean reset help

## Install dependencies
install:
	$(PY) -m pip install -r requirements.txt

## One-time project dirs (safe to re-run)
setup:
	mkdir -p data/raw data/interim data/processed db models
	# If you actually have a bootstrap script, uncomment the next line:
	# $(PY) sql/bootstrap.py

## Generate synthetic data and load SQLite
data:
	$(PY) -m src.data.generate_data
	$(PY) -m src.data.load_to_sqlite

## (Optional) EDA report if you have it
eda:
	$(PY) -m src.viz.eda_report

## Launch Streamlit
app:
	streamlit run app/Home.py

# -------- Sprint 2 --------

## Train + calibrate model
train:
	$(PY) -m src.models.train_model

## (Optional) Score assets into risk_scores table
score:
	$(PY) -m src.models.score_assets

## SHAP artifacts (use env knobs: RISK_SHAP_TOPK, RISK_SHAP_TREES)
shap:
	$(PY) -m src.models.shap_explain

## Monte Carlo vendor concentration simulation
sim:
	$(PY) -m src.sim.vendor_monte_carlo

# -------- Sprint 3 --------

## NLP zero-shot classification + relevance scoring
nlp:
	$(PY) -m src.nlp.emerging_risks

## Generate 2-page executive PDF
report:
	$(PY) -m src.docs.make_report

## Full pipeline (no app)
all: data train shap sim nlp

# -------- QA / Utilities --------

## Run tests
test:
	pytest -q

## Clean artifacts (safe)
clean:
	rm -f data/processed/*.png data/processed/*.csv data/processed/*.parquet
	rm -f models/*.joblib
	rm -f db/risk.db

## Full reset (careful)
reset: clean
	rm -rf data/raw/* data/interim/* data/processed/*
	mkdir -p data/raw data/interim data/processed db models
	# $(PY) sql/bootstrap.py

## Help
help:
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:|^##' Makefile | sed -e 's/:.*##/: /' -e 's/##//' | awk 'BEGIN {FS=": "}; /^[a-zA-Z_-]+:/ {printf "  %-12s %s\n", $$1, $$2}'
