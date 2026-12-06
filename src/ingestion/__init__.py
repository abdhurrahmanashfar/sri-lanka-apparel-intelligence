"""Data ingestion utilities."""
from pathlib import Path

import pandas as pd

from src.config import DATA_INTERIM, DATA_RAW


def load_csv(path) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Dataset not found: {p}")
    return pd.read_csv(p)


def save_parquet(df: pd.DataFrame, path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p, index=False)
    return p


def ingest_garment() -> pd.DataFrame:
    src = DATA_RAW / "garment_productivity" / "garments_worker_productivity.csv"
    df = load_csv(src)
    out = DATA_INTERIM / "garment_productivity.parquet"
    save_parquet(df, out)
    return df
