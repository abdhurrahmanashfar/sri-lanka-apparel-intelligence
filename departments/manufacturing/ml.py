"""Manufacturing productivity ML pipeline."""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from src.config import MODELS_EVAL, MODELS_TRAINED
from src.preprocessing import clean_garment

NUM = ["targeted_productivity", "smv", "wip", "over_time", "incentive", "idle_time", "idle_men", "no_of_style_change", "no_of_workers"]
CAT = ["department", "quarter", "day"]


def build_pipeline(model):
    pre = ColumnTransformer([
        ("num", StandardScaler(), NUM),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
    ])
    return Pipeline([("pre", pre), ("model", model)])


def _week_split(df):
    df = df.copy()
    df["_week"] = df["date"].dt.to_period("W").astype(str)
    weeks = sorted(df["_week"].unique())
    cutoff = int(len(weeks) * 0.8)
    train_weeks = set(weeks[:cutoff])
    test_weeks = set(weeks[cutoff:])
    train_mask = df["_week"].isin(train_weeks)
    test_mask = df["_week"].isin(test_weeks)
    assert not (train_mask & test_mask).any()
    return df[train_mask].copy(), df[test_mask].copy(), train_weeks, test_weeks


def train(df: pd.DataFrame) -> dict:
    df = clean_garment(df)
    train_df, test_df, train_weeks, test_weeks = _week_split(df)

    Xtr = train_df[NUM + CAT]
    ytr = train_df["actual_productivity"]
    Xte = test_df[NUM + CAT]
    yte = test_df["actual_productivity"]
    gtr = train_df["_week"]

    candidates = {
        "dummy_mean": DummyRegressor(strategy="mean"),
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
        "gradient_boosting": GradientBoostingRegressor(random_state=42),
        "xgboost": XGBRegressor(n_estimators=200, random_state=42, n_jobs=-1, verbosity=0),
    }

    results = {}
    best_name, best_score, best_pipe = "dummy_mean", -np.inf, None
    gkf = GroupKFold(n_splits=5)
    for name, m in candidates.items():
        pipe = build_pipeline(m)
        cv = cross_val_score(pipe, Xtr, ytr, cv=gkf.split(Xtr, ytr, groups=gtr), scoring="r2")
        results[name] = {
            "cv_r2_mean": round(float(cv.mean()), 4),
            "cv_r2_std": round(float(cv.std()), 4),
        }
        if name != "dummy_mean" and cv.mean() > best_score:
            best_score = cv.mean()
            best_name = name

    # fit selected model on full training set
    best_pipe = build_pipeline(candidates[best_name])
    best_pipe.fit(Xtr, ytr)

    # evaluate once on untouched holdout
    pred = best_pipe.predict(Xte)
    mae = mean_absolute_error(yte, pred)
    rmse = mean_squared_error(yte, pred) ** 0.5
    r2 = r2_score(yte, pred)
    dummy_pipe = build_pipeline(DummyRegressor(strategy="mean"))
    dummy_pipe.fit(Xtr, ytr)
    dummy_pred = dummy_pipe.predict(Xte)
    dummy_r2 = r2_score(yte, dummy_pred)

    results[best_name].update({
        "holdout_mae": round(float(mae), 4),
        "holdout_rmse": round(float(rmse), 4),
        "holdout_r2": round(float(r2), 4),
        "dummy_holdout_r2": round(float(dummy_r2), 4),
    })

    MODELS_TRAINED.mkdir(parents=True, exist_ok=True)
    MODELS_EVAL.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipe, MODELS_TRAINED / "manufacturing_productivity.joblib")
    with open(MODELS_EVAL / "manufacturing_results.json", "w") as f:
        json.dump({
            "best": best_name,
            "results": results,
            "validation": "GroupKFold by week on training; chronological week holdout",
            "train_weeks": len(train_weeks),
            "test_weeks": len(test_weeks),
            "overlap_weeks": 0,
        }, f, indent=2)
    return {"best": best_name, "results": results}


if __name__ == "__main__":
    from src.ingestion import ingest_garment
    df = ingest_garment()
    print(train(df))
