"""FastAPI application."""
from pathlib import Path

import pandas as pd
from fastapi import FastAPI

from src.config import APP_TITLE, DATA_INTERIM
from src.dataset_registry import read_registry

app = FastAPI(title=APP_TITLE)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/datasets")
def datasets():
    return read_registry()


@app.get("/api/manufacturing/overview")
def mfg_overview():
    p = DATA_INTERIM / "garment_productivity.parquet"
    if not p.exists():
        return {"available": False}
    from departments.manufacturing import by_department, productivity_summary
    from src.preprocessing import clean_garment
    df = clean_garment(pd.read_parquet(p))
    return {"available": True, "summary": productivity_summary(df), "by_department": by_department(df).to_dict(orient="records")}


@app.get("/api/models")
def models():
    import json
    p = Path("models/evaluation/manufacturing_results.json")
    if not p.exists():
        return {"available": False}
    return {"available": True, "data": json.loads(p.read_text())}
