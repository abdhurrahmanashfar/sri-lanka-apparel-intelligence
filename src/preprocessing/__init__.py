"""Preprocessing utilities."""
import pandas as pd

from departments.manufacturing.schema import (
    DEPARTMENT_DISPLAY_MAP,
    validate_schema,
)


def clean_garment(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean garment productivity dataset.
    
    Preserves original source values. Adds display-normalised columns.
    Does not clip productivity - values > 1.0 are valid (overachievement).
    """
    df = df.copy()
    
    # Parse date
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y", errors="coerce")
    
    # Preserve original department, add display-normalised version
    df["department_original"] = df["department"].astype(str)
    df["department"] = df["department_original"].map(DEPARTMENT_DISPLAY_MAP).fillna(df["department_original"])
    
    # Fill WIP missing with median by department
    df["wip"] = df.groupby("department")["wip"].transform(lambda s: s.fillna(s.median()))
    df["wip"] = df["wip"].fillna(df["wip"].median())
    
    # Add productivity as percentage for display (not clipping - values > 1.0 are valid)
    df["actual_productivity_pct"] = df["actual_productivity"] * 100
    df["targeted_productivity_pct"] = df["targeted_productivity"] * 100
    
    # Add productivity gap
    df["productivity_gap_pct"] = df["actual_productivity_pct"] - df["targeted_productivity_pct"]
    
    return df


def validate_garment_data(df: pd.DataFrame) -> dict:
    """Validate garment data against schema."""
    return validate_schema(df)
