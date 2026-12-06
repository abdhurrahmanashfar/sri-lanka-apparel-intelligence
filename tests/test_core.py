"""Tests for dataset registry and ingestion."""
from src.dataset_registry import read_registry
from src.ingestion import ingest_garment
from src.preprocessing import clean_garment
from src.validation import basic_quality_score


def test_registry_nonempty():
    reg = read_registry()
    assert len(reg) > 0
    assert all("acquisition_status" in r for r in reg)


def test_ingest_garment():
    df = ingest_garment()
    assert df.shape[0] == 1197
    assert "actual_productivity" in df.columns


def test_clean_garment():
    raw = ingest_garment()
    clean = clean_garment(raw)
    assert clean["actual_productivity"].between(0, 1).all()
    assert clean["wip"].isna().sum() == 0


def test_ml_prediction():
    import joblib
    from pathlib import Path
    p = Path("models/trained/manufacturing_productivity.joblib")
    assert p.exists()
    model = joblib.load(p)
    import pandas as pd
    X = pd.DataFrame([{
        "targeted_productivity": 0.8, "smv": 26.0, "wip": 1000.0, "over_time": 7000,
        "incentive": 90, "idle_time": 0.0, "idle_men": 0, "no_of_style_change": 0,
        "no_of_workers": 59.0, "department": "sweing", "quarter": "Quarter1", "day": "Thursday"
    }])
    pred = model.predict(X)
    assert 0 <= float(pred[0]) <= 1
