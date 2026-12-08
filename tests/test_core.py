"""Tests for dataset registry and ingestion."""
from src.dataset_registry import read_registry
from src.ingestion import ingest_garment
from src.preprocessing import clean_garment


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
    # Productivity values can exceed 1.0 (overachievement) - not clipped
    assert clean["actual_productivity"].notna().all()
    assert clean["wip"].isna().sum() == 0
    # Percentage columns should exist
    assert "actual_productivity_pct" in clean.columns
    assert "targeted_productivity_pct" in clean.columns
    assert "productivity_gap_pct" in clean.columns


def test_no_week_overlap():
    from departments.manufacturing.ml import _week_split
    from src.ingestion import ingest_garment
    from src.preprocessing import clean_garment
    df = clean_garment(ingest_garment())
    train_df, test_df, train_weeks, test_weeks = _week_split(df)
    assert len(train_weeks & test_weeks) == 0
    assert len(train_df) > 0 and len(test_df) > 0
