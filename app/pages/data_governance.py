"""Data Governance dashboard module."""

import pandas as pd
import plotly.graph_objects as go

from app.components.charts import (
    donut_chart,
    horizontal_bar_chart,
    status_donut_chart,
)
from app.theme import THEME
from src.config import DATA_INTERIM
from src.dataset_registry import read_registry


def get_dataset_inventory() -> pd.DataFrame:
    """Get dataset registry as DataFrame with computed fields."""
    reg = read_registry()
    df = pd.DataFrame(reg)
    if df.empty:
        return df
    # Add computed fields
    df["is_downloaded"] = df["acquisition_status"] == "VERIFIED_DOWNLOADED"
    df["is_restricted"] = df["acquisition_status"] == "VERIFIED_ACCESS_RESTRICTED"
    df["is_pending"] = df["acquisition_status"] == "VERIFIED_LISTED_DOWNLOAD_UNCONFIRMED"
    df["is_unverified"] = df["acquisition_status"].isin(["NOT_VERIFIED", "NOT_USED"])
    return df


def get_data_quality_metrics() -> dict:
    """Compute data quality metrics from processed datasets."""
    metrics = {}
    garment_path = DATA_INTERIM / "garment_productivity.parquet"
    if garment_path.exists():
        import pandas as pd
        df = pd.read_parquet(garment_path)
        metrics["garment_productivity"] = {
            "records": len(df),
            "columns": len(df.columns),
            "missing_pct": round(df.isna().mean().mean() * 100, 2),
            "duplicate_rows": int(df.duplicated().sum()),
            "completeness": round((1 - df.isna().mean().mean()) * 100, 2),
        }
    return metrics


def get_freshness_metrics() -> pd.DataFrame:
    """Get dataset freshness information."""
    reg = read_registry()
    rows = []
    for r in reg:
        rows.append({
            "dataset_id": r.get("dataset_id", ""),
            "dataset_name": r.get("dataset_name", ""),
            "publication_date": r.get("publication_date", "Unknown"),
            "retrieval_date": r.get("retrieval_date", "Not recorded"),
            "acquisition_status": r.get("acquisition_status", "Unknown"),
        })
    return pd.DataFrame(rows)


def get_lineage_info() -> dict:
    """Get data lineage information for each dataset."""
    lineage = {
        "uci_garment_productivity": {
            "source": "UCI ML Repository",
            "raw": "data/raw/garment_productivity/garments_worker_productivity.csv",
            "validated": "src/validation/__init__.py",
            "processed": "data/interim/garment_productivity.parquet",
            "analytics": "departments/manufacturing/__init__.py",
            "ml": "departments/manufacturing/ml.py",
            "dashboard": "app/dashboard/main.py (Manufacturing page)",
        }
    }
    return lineage


def governance_checklist() -> pd.DataFrame:
    """Generate governance control checklist."""
    checks = [
        {"control_id": "GV-01", "control": "Dataset source verified", "evidence": "Registry documents publisher & URL", "status": "Verified"},
        {"control_id": "GV-02", "control": "Licence documented", "evidence": "Registry includes licence field", "status": "Verified"},
        {"control_id": "GV-03", "control": "Data dictionary available", "evidence": "Not yet created", "status": "Not Verified"},
        {"control_id": "GV-04", "control": "Data owner identified", "evidence": "Public datasets - no single owner", "status": "Not Applicable"},
        {"control_id": "GV-05", "control": "Retention policy documented", "evidence": "Not documented", "status": "Not Verified"},
        {"control_id": "GV-06", "control": "Access restrictions documented", "evidence": "Registry includes restrictions field", "status": "Verified"},
        {"control_id": "GV-07", "control": "Processing traceability", "evidence": "Pipeline: raw -> interim -> processed", "status": "Verified"},
        {"control_id": "GV-08", "control": "Quality validation implemented", "evidence": "src/validation/__init__.py", "status": "Verified"},
        {"control_id": "GV-09", "control": "Publication approval process", "evidence": "Not formalised", "status": "Not Verified"},
        {"control_id": "GV-10", "control": "Source attribution maintained", "evidence": "Registry & dashboard citations", "status": "Verified"},
    ]
    return pd.DataFrame(checks)


def render_data_governance_dashboard():
    """Render the Data Governance & Quality dashboard page."""
    import streamlit as st

    from app.theme import (
        chart_container,
        empty_state,
        inject_theme,
        section_header,
    )
    
    inject_theme()
    st.title("Data Governance & Quality")
    st.caption("Data reliability, quality, traceability, licensing and lifecycle management")
    
    inv_df = get_dataset_inventory()
    quality_metrics = get_data_quality_metrics()
    freshness_df = get_freshness_metrics()
    lineage = get_lineage_info()
    checklist_df = governance_checklist()
    
    # KPI Row
    c1, c2, c3, c4 = st.columns(4)
    total = len(inv_df)
    downloaded = int(inv_df["is_downloaded"].sum()) if not inv_df.empty else 0
    restricted = int(inv_df["is_restricted"].sum()) if not inv_df.empty else 0
    pending = int(inv_df["is_pending"].sum()) if not inv_df.empty else 0
    
    c1.metric("Total Datasets", total)
    c2.metric("Downloaded", downloaded, delta=f"{downloaded/total*100:.0f}%" if total else "0%")
    c3.metric("Access Restricted", restricted)
    c4.metric("Pending Acquisition", pending)
    
    st.markdown("---")
    
    # Dataset Inventory Section
    section_header("Dataset Inventory", "Overview of all registered datasets by status, department and publisher")
    
    if not inv_df.empty:
        col1, col2 = st.columns(2)
        with col1:
            status_counts = {
                "Downloaded": downloaded,
                "Access Restricted": restricted,
                "Pending": pending,
                "Unverified": int(inv_df["is_unverified"].sum()),
            }
            fig = status_donut_chart(status_counts, "Acquisition Status Distribution")
            chart_container(fig, "Dataset Acquisition Status", source="Dataset Registry")
        
        with col2:
            dept_counts = inv_df["intended_use"].apply(lambda x: x.split()[0] if isinstance(x, str) else "Unknown").value_counts().reset_index()
            dept_counts.columns = ["department", "count"]
            fig = horizontal_bar_chart(dept_counts, "count", "department", "Datasets by Intended Department")
            chart_container(fig, "Datasets by Department", source="Dataset Registry")
        
        col3, col4 = st.columns(2)
        with col3:
            publisher_counts = inv_df["publisher"].value_counts().reset_index()
            publisher_counts.columns = ["publisher", "count"]
            fig = horizontal_bar_chart(publisher_counts, "count", "publisher", "Datasets by Publisher")
            chart_container(fig, "Datasets by Publisher", source="Dataset Registry")
        
        with col4:
            licence_counts = inv_df["licence"].value_counts().reset_index()
            licence_counts.columns = ["licence", "count"]
            fig = donut_chart(licence_counts, "count", "licence", "License Distribution", max_categories=6)
            chart_container(fig, "License Distribution", source="Dataset Registry")
    else:
        empty_state("No datasets registered in the registry.")
    
    st.markdown("---")
    
    # Data Quality Section
    section_header("Data Quality", "Completeness, validity and consistency metrics for processed datasets")
    
    if quality_metrics:
        for ds_name, metrics in quality_metrics.items():
            col1, col2, col3, col4, col5 = st.columns(5)
            col1.metric("Records", f"{metrics['records']:,}")
            col2.metric("Columns", metrics['columns'])
            col3.metric("Completeness", f"{metrics['completeness']:.1f}%")
            col4.metric("Missing %", f"{metrics['missing_pct']:.2f}%")
            col5.metric("Duplicates", metrics['duplicate_rows'])
            
            # Missing by column chart
            garment_path = DATA_INTERIM / "garment_productivity.parquet"
            if garment_path.exists():
                df = pd.read_parquet(garment_path)
                missing_df = pd.DataFrame({
                    "column": df.columns,
                    "missing_pct": (df.isna().mean() * 100).values
                }).sort_values("missing_pct", ascending=False)
                missing_df = missing_df[missing_df["missing_pct"] > 0]
                if not missing_df.empty:
                    fig = horizontal_bar_chart(missing_df, "missing_pct", "column", f"Missing Values by Column - {ds_name}")
                    chart_container(fig, f"Missing Values by Column - {ds_name}", source="Processed Dataset")
                else:
                    st.success("No missing values in processed dataset.")
    else:
        empty_state("No processed datasets available for quality assessment.")
    
    st.markdown("---")
    
    # Data Freshness & Lifecycle
    section_header("Data Freshness & Lifecycle", "Publication dates, retrieval timestamps and processing status")
    
    if not freshness_df.empty:
        st.dataframe(freshness_df, use_container_width=True, hide_index=True)
        
        # Freshness status chart
        freshness_df["has_retrieval"] = freshness_df["retrieval_date"] != "Not recorded"
        fresh_counts = freshness_df["has_retrieval"].value_counts().reset_index()
        fresh_counts.columns = ["has_retrieval", "count"]
        fresh_counts["has_retrieval"] = fresh_counts["has_retrieval"].map({True: "Retrieved", False: "Not Retrieved"})
        fig = donut_chart(fresh_counts, "count", "has_retrieval", "Dataset Retrieval Status")
        chart_container(fig, "Dataset Retrieval Status", source="Dataset Registry")
    else:
        empty_state("No freshness data available.")
    
    st.markdown("---")
    
    # Data Lineage
    section_header("Data Lineage", "End-to-end traceability from source to dashboard")
    
    for ds_id, stages in lineage.items():
        with st.expander(f"Lineage: {ds_id}"):
            lineage_df = pd.DataFrame([{"stage": k, "location": v} for k, v in stages.items()])
            st.dataframe(lineage_df, use_container_width=True, hide_index=True)
            
            # Visual lineage
            stages_list = list(stages.keys())
            fig = go.Figure()
            for i, stage in enumerate(stages_list):
                fig.add_annotation(
                    x=i, y=0, text=stage.replace("_", " ").title(),
                    showarrow=False, font={"size": 11, "color": THEME.navy},
                    bgcolor=THEME.blue_pale, bordercolor=THEME.blue, borderwidth=1,
                    borderpad=8, borderradius=6,
                )
                if i < len(stages_list) - 1:
                    fig.add_annotation(
                        x=i + 0.5, y=0, text="→", showarrow=False,
                        font={"size": 18, "color": THEME.grey_500},
                    )
            fig.update_layout(
                xaxis={"visible": False, "range": [-0.5, len(stages_list) - 0.5]},
                yaxis={"visible": False, "range": [-0.5, 0.5]},
                height=100, margin={"l": 10, "r": 10, "t": 10, "b": 10},
                plot_bgcolor=THEME.white, paper_bgcolor=THEME.white,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    
    st.markdown("---")
    
    # Governance Control Panel
    section_header("Governance Control Panel", "Compliance checklist for data governance controls")
    
    # Status summary
    status_counts = checklist_df["status"].value_counts().reset_index()
    status_counts.columns = ["status", "count"]
    col1, col2 = st.columns([1, 3])
    with col1:
        fig = status_donut_chart(
            dict(zip(status_counts["status"], status_counts["count"])),
            "Control Status",
            color_map={"Verified": THEME.success, "Not Verified": THEME.warning, "Not Applicable": THEME.grey_500}
        )
        chart_container(fig, "Control Compliance Status")
    with col2:
        st.dataframe(checklist_df, use_container_width=True, hide_index=True)
    
    # Export governance report
    if st.button("Export Governance Report (JSON)"):
        import json
        from datetime import datetime
        report = {
            "generated_at": datetime.now().isoformat(),
            "inventory": inv_df.to_dict(orient="records") if not inv_df.empty else [],
            "quality_metrics": quality_metrics,
            "freshness": freshness_df.to_dict(orient="records") if not freshness_df.empty else [],
            "lineage": lineage,
            "checklist": checklist_df.to_dict(orient="records"),
        }
        st.download_button(
            "Download Report",
            data=json.dumps(report, indent=2),
            file_name=f"governance_report_{datetime.now().strftime('%Y%m%d')}.json",
            mime="application/json"
        )

