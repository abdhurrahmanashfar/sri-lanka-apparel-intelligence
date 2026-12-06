"""Streamlit entrypoint."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from departments.manufacturing import (
    by_department,
    by_team,
    correlation_matrix,
    productivity_summary,
)
from src.config import APP_TITLE, DATA_INTERIM
from src.dataset_registry import read_registry
from src.preprocessing import clean_garment
from src.validation import basic_quality_score, missing_summary

st.set_page_config(page_title=APP_TITLE, layout="wide")

st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", [
    "Executive Overview", "Manufacturing", "Quality", "Supply Chain",
    "Human Resources", "Finance", "Sustainability", "Data Explorer", "ML Models", "About"
])

st.title(APP_TITLE)
st.caption("Independent research & portfolio project. Not affiliated with MAS Holdings.")


def load_garment():
    p = DATA_INTERIM / "garment_productivity.parquet"
    if not p.exists():
        from src.ingestion import ingest_garment
        ingest_garment()
    return clean_garment(pd.read_parquet(p))


if page == "Executive Overview":
    st.header("Executive Overview")
    reg = read_registry()
    st.subheader("Dataset Availability")
    st.dataframe(pd.DataFrame(reg)[["dataset_id", "dataset_name", "acquisition_status", "licence"]], use_container_width=True)
    try:
        df = load_garment()
        s = productivity_summary(df)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Garment records", s["records"])
        c2.metric("Mean actual productivity", s["mean_actual"])
        c3.metric("Mean targeted", s["mean_targeted"])
        c4.metric("Avg gap", s["gap"])
    except (FileNotFoundError, ValueError, OSError) as e:
        st.warning(f"Manufacturing data unavailable: {e}")

elif page == "Manufacturing":
    st.header("Manufacturing & Production Analytics")
    df = load_garment()
    s = productivity_summary(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Records", s["records"]); c2.metric("Mean actual", s["mean_actual"])
    c3.metric("Mean targeted", s["mean_targeted"]); c4.metric("Avg gap", s["gap"])
    st.subheader("By Department")
    st.dataframe(by_department(df), use_container_width=True)
    st.subheader("By Team (top 10)")
    st.dataframe(by_team(df).head(10), use_container_width=True)
    st.subheader("Correlation Matrix")
    st.dataframe(correlation_matrix(df), use_container_width=True)

elif page == "Quality":
    st.header("Quality Assurance & Defect Detection")
    st.info("No verified fabric defect dataset acquired yet. Module architecture ready; pending dataset acquisition (AITEX / DME).")

elif page == "Supply Chain":
    st.header("Supply Chain & Inventory Intelligence")
    st.info("UN Comtrade apparel (HS 61/62) acquisition pending (API key). Architecture ready.")

elif page == "Human Resources":
    st.header("Human Resources & Workforce Analytics")
    st.info("ILOSTAT / World Bank Enterprise Survey access pending registration. Architecture ready.")

elif page == "Finance":
    st.header("Financial & Business Performance Analytics")
    st.info("Public company financial data acquisition pending. Architecture ready.")

elif page == "Sustainability":
    st.header("Sustainability & Energy Intelligence")
    st.info("MAS Impact Report acquisition pending verification. Architecture ready.")

elif page == "Data Explorer":
    st.header("Data Explorer")
    reg = read_registry()
    st.dataframe(pd.DataFrame(reg), use_container_width=True)
    try:
        df = load_garment()
        st.subheader("Garment dataset sample")
        st.dataframe(df.head(20), use_container_width=True)
        st.subheader("Missing-value summary")
        st.dataframe(missing_summary(df), use_container_width=True)
        st.metric("Data quality score", basic_quality_score(df))
    except (FileNotFoundError, ValueError, OSError) as e:
        st.warning(str(e))

elif page == "ML Models":
    st.header("ML Model Performance")
    p = Path("models/evaluation/manufacturing_results.json")
    if p.exists():
        import json
        data = json.loads(p.read_text())
        st.write("Best model:", data["best"])
        st.dataframe(pd.DataFrame(data["results"]).T, use_container_width=True)
    else:
        st.info("Run training: python -m departments.manufacturing.ml")

elif page == "About":
    st.header("About")
    st.markdown("""
    **Sri Lanka Apparel Intelligence Platform** — independent research & portfolio project.
    Not commissioned or endorsed by MAS Holdings.
    """)
