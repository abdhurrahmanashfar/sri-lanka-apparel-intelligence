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


def test_quality_score():
    df = clean_garment(ingest_garment())
    q = basic_quality_score(df)
    assert 0 <= q <= 1
