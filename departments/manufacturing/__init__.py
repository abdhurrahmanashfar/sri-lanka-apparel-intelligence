"""Manufacturing analytics."""
import numpy as np
import pandas as pd


def productivity_summary(df: pd.DataFrame) -> dict:
    return {
        "records": len(df),
        "mean_actual": round(float(df["actual_productivity"].mean()), 4),
        "mean_targeted": round(float(df["targeted_productivity"].mean()), 4),
        "gap": round(float((df["actual_productivity"] - df["targeted_productivity"]).mean()), 4),
        "std_actual": round(float(df["actual_productivity"].std()), 4),
    }


def by_department(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("department").agg(
        records=("actual_productivity", "count"),
        mean_actual=("actual_productivity", "mean"),
        mean_targeted=("targeted_productivity", "mean"),
        mean_smv=("smv", "mean"),
        mean_workers=("no_of_workers", "mean"),
    ).reset_index()
    return g.round(4)


def by_team(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("team").agg(
        records=("actual_productivity", "count"),
        mean_actual=("actual_productivity", "mean"),
    ).reset_index().sort_values("mean_actual", ascending=False)
    return g.round(4)


def correlation_matrix(df: pd.DataFrame):
    num = df.select_dtypes(include=[np.number])
    return num.corr().round(3)
