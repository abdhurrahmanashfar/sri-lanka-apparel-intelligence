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
from sklearn.model_selection import GroupKFold, cross_val_score, train_test_split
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


def train(df: pd.DataFrame) -> dict:
    df = clean_garment(df)
    X = df[NUM + CAT]
    y = df["actual_productivity"]
    groups = df["date"].dt.to_period("W").astype(str)

    Xtr, Xte, ytr, yte, gtr, _ = train_test_split(
        X, y, groups, test_size=0.2, random_state=42
    )

    candidates = {
        "dummy_mean": DummyRegressor(strategy="mean"),
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
        "gradient_boosting": GradientBoostingRegressor(random_state=42),
        "xgboost": XGBRegressor(n_estimators=200, random_state=42, n_jobs=-1, verbosity=0),
    }

    results = {}
    best_name, best_score, best_pipe = None, -np.inf, None
    gkf = GroupKFold(n_splits=5)
    for name, m in candidates.items():
        pipe = build_pipeline(m)
        cv_scores = cross_val_score(pipe, Xtr, ytr, cv=gkf.split(Xtr, ytr, groups=gtr), scoring="r2")
        pipe.fit(Xtr, ytr)
        pred = pipe.predict(Xte)
        mae = mean_absolute_error(yte, pred)
        rmse = mean_squared_error(yte, pred) ** 0.5
        r2 = r2_score(yte, pred)
        results[name] = {
            "mae": round(float(mae), 4),
            "rmse": round(float(rmse), 4),
            "r2": round(float(r2), 4),
            "cv_r2_mean": round(float(cv_scores.mean()), 4),
            "cv_r2_std": round(float(cv_scores.std()), 4),
        }
        if r2 > best_score and name != "dummy_mean":
            best_score, best_name, best_pipe = r2, name, pipe

    MODELS_TRAINED.mkdir(parents=True, exist_ok=True)
    MODELS_EVAL.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipe, MODELS_TRAINED / "manufacturing_productivity.joblib")
    with open(MODELS_EVAL / "manufacturing_results.json", "w") as f:
        json.dump({"best": best_name, "results": results, "validation": "GroupKFold by week + 20% holdout"}, f, indent=2)
    return {"best": best_name, "results": results}


if __name__ == "__main__":
    from src.ingestion import ingest_garment
    df = ingest_garment()
    print(train(df))
