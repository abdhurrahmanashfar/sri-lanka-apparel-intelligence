"""Validation utilities."""
import pandas as pd


def missing_summary(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({
        "column": df.columns,
        "missing": df.isna().sum().values,
        "missing_pct": (df.isna().mean() * 100).round(2).values,
        "dtype": [str(t) for t in df.dtypes],
    })
    return out


def duplicate_count(df: pd.DataFrame) -> int:
    return int(df.duplicated().sum())


def basic_quality_score(df: pd.DataFrame) -> float:
    total = df.size
    missing = df.isna().sum().sum()
    dup = duplicate_count(df) * len(df.columns)
    score = 1.0 - (missing + dup) / max(total, 1)
    return round(float(score), 4)
