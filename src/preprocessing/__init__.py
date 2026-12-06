"""Preprocessing utilities."""
import pandas as pd


def clean_garment(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y", errors="coerce")
    # normalise department label
    df["department"] = df["department"].astype(str).str.strip().str.lower()
    # fill wip missing with median by department
    df["wip"] = df.groupby("department")["wip"].transform(lambda s: s.fillna(s.median()))
    df["wip"] = df["wip"].fillna(df["wip"].median())
    # clip productivity to [0,1]
    df["actual_productivity"] = df["actual_productivity"].clip(0, 1)
    df["targeted_productivity"] = df["targeted_productivity"].clip(0, 1)
    return df
