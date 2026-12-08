"""Streamlit entrypoint - Enterprise Decision Intelligence Dashboard."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.pages.data_governance import render_data_governance_dashboard
from app.pages.data_security import render_data_security_dashboard
from app.pages.decision_support import render_decision_support_centre
from app.theme import (
    chart_container,
    empty_state,
    inject_theme,
    insight_card,
    section_header,
)
from departments.manufacturing import (
    correlation_heatmap_chart,
    day_of_week_chart,
    idle_time_chart,
    incentive_vs_productivity_chart,
    overtime_vs_productivity_chart,
    productivity_box_plot,
    productivity_by_department_chart,
    productivity_by_team_chart,
    productivity_distribution_chart,
    productivity_summary,
    productivity_trend_chart,
    quarterly_productivity_chart,
    smv_vs_productivity_chart,
    style_change_chart,
    wip_vs_productivity_chart,
    workers_vs_productivity_chart,
)
from src.config import APP_TITLE, DATA_INTERIM
from src.dataset_registry import read_registry
from src.preprocessing import clean_garment
from src.validation import basic_quality_score, missing_summary

st.set_page_config(page_title=APP_TITLE, layout="wide", initial_sidebar_state="expanded")

inject_theme()

st.sidebar.title("Sri Lanka Apparel Intelligence")
st.sidebar.caption("Enterprise Decision Intelligence Platform")

# Build navigation dynamically based on data availability
reg = read_registry()
has_manufacturing = any(r.get("acquisition_status") == "VERIFIED_DOWNLOADED" for r in reg)

nav_pages = [
    "📊 Executive Overview",
]
if has_manufacturing:
    nav_pages.append("🏭 Manufacturing & Production")
nav_pages.extend([
    "📋 Data Governance & Quality",
    "🔒 Data Security & Protection",
    "🎯 Decision Support Centre",
    "📁 Data Explorer",
    "🤖 ML Models",
    "ℹ️ About & Methodology",
])

page = st.sidebar.radio("Navigation", nav_pages)

st.title(APP_TITLE)
st.caption("Independent research & portfolio project. Not affiliated with MAS Holdings.")


def load_garment():
    p = DATA_INTERIM / "garment_productivity.parquet"
    if not p.exists():
        from src.ingestion import ingest_garment
        ingest_garment()
    return clean_garment(pd.read_parquet(p))


# ============================================================
# EXECUTIVE OVERVIEW
# ============================================================
if page == "📊 Executive Overview":
    st.header("Executive Overview")
    st.markdown("Key performance indicators and cross-domain insights from verified data sources")
    
    df = None
    try:
        df = load_garment()
    except (FileNotFoundError, ValueError, OSError) as e:
        st.warning(f"Manufacturing data unavailable: {e}")
    
    # KPI Cards
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    
    # Manufacturing KPIs
    if df is not None:
        s = productivity_summary(df)
        c1.metric("Garment Records", f"{s['records']:,}")
        c2.metric("Mean Actual Productivity", f"{s['mean_actual_pct']:.1f}%")
        c3.metric("Mean Targeted Productivity", f"{s['mean_targeted_pct']:.1f}%")
        c4.metric("Avg Gap (Actual - Target)", f"{s['gap_pct']:+.1f} pp", delta_color="inverse" if s['gap_pct'] < 0 else "normal")
    else:
        c1.metric("Garment Records", "—")
        c2.metric("Mean Actual Productivity", "—")
        c3.metric("Mean Targeted Productivity", "—")
        c4.metric("Avg Gap", "—")
    
    # Dataset coverage
    total_ds = len(reg)
    downloaded = sum(1 for r in reg if r.get("acquisition_status") == "VERIFIED_DOWNLOADED")
    c5.metric("Datasets Downloaded", f"{downloaded}/{total_ds}")
    
    # Data quality
    if df is not None:
        quality = basic_quality_score(df)
        c6.metric("Data Quality Score", f"{quality:.0%}")
    else:
        c6.metric("Data Quality Score", "—")
    
    st.markdown("---")
    
    # Executive Charts Row 1
    if df is not None:
        col1, col2 = st.columns(2)
        with col1:
            fig = productivity_trend_chart(df, height=350)
            chart_container(fig, "Daily Actual vs Targeted Productivity", source="UCI Garment Productivity Dataset", period="2015")
        with col2:
            fig = productivity_by_department_chart(df, height=350)
            chart_container(fig, "Average Productivity by Department", source="UCI Garment Productivity Dataset", period="2015")
        
        col3, col4 = st.columns(2)
        with col3:
            fig = productivity_distribution_chart(df, height=350)
            chart_container(fig, "Distribution of Actual Productivity", source="UCI Garment Productivity Dataset", period="2015")
        with col4:
            fig = productivity_by_team_chart(df, height=350)
            chart_container(fig, "Top 15 Production Teams by Average Productivity", source="UCI Garment Productivity Dataset", period="2015")
        
        # Additional charts
        col5, col6 = st.columns(2)
        with col5:
            fig = quarterly_productivity_chart(df, height=350)
            chart_container(fig, "Quarterly Productivity: Actual vs Targeted", source="UCI Garment Productivity Dataset", period="2015")
        with col6:
            fig = day_of_week_chart(df, height=350)
            chart_container(fig, "Average Productivity by Day of Week", source="UCI Garment Productivity Dataset", period="2015")
    else:
        empty_state("Manufacturing data not available. Run ingestion pipeline to load UCI garment productivity dataset.")
    
    # Dataset Availability Overview
    st.markdown("---")
    section_header("Dataset Availability Overview", "Status of all registered data sources across domains")
    
    if reg:
        reg_df = pd.DataFrame(reg)
        status_display = reg_df[["dataset_id", "dataset_name", "publisher", "acquisition_status", "licence", "intended_use"]]
        st.dataframe(status_display, use_container_width=True, hide_index=True)
        
        # Status chart
        status_counts = reg_df["acquisition_status"].value_counts().reset_index()
        status_counts.columns = ["status", "count"]
        from app.components.charts import donut_chart
        fig = donut_chart(status_counts, "count", "status", "Dataset Acquisition Status", max_categories=6)
        chart_container(fig, "Dataset Acquisition Status", source="Dataset Registry")
    else:
        empty_state("No datasets registered.")
    
    # Executive Insights
    st.markdown("---")
    section_header("Management Insights & Decision Support", "Automated insights derived from actual analytical results")
    
    if df is not None:
        # Productivity trend insight
        df_sorted = df.sort_values("date")
        recent = df_sorted.tail(100)["actual_productivity_pct"].mean()
        earlier = df_sorted.head(100)["actual_productivity_pct"].mean()
        pct_change = (recent - earlier) / earlier * 100 if earlier != 0 else 0
        
        insight_card(
            "Productivity Trend",
            f"{pct_change:+.1f}% change (recent vs early period)",
            f"Recent 100 records: {recent:.1f}% | Early 100 records: {earlier:.1f}% | Source: UCI Dataset | Limitation: Single factory, Bangladesh 2015",
            "success" if pct_change > 0 else "warning"
        )
        
        # Department gap
        dept_perf = df.groupby("department")["actual_productivity_pct"].mean()
        gap = dept_perf.max() - dept_perf.min()
        insight_card(
            "Department Performance Gap",
            f"{gap:.1f} pp between best and worst department",
            f"Best: {dept_perf.idxmax()} ({dept_perf.max():.1f}%) | Worst: {dept_perf.idxmin()} ({dept_perf.min():.1f}%) | Investigate process differences",
            "warning"
        )
        
        # Data coverage
        insight_card(
            "Data Coverage Gap",
            f"Only {downloaded}/{total_ds} datasets acquired",
            "Supply Chain, HR, Finance, Sustainability dashboards show empty states. Priority: acquire UN Comtrade, ILOSTAT, CSE financial data.",
            "danger"
        )
    else:
        insight_card(
            "No Manufacturing Data",
            "Cannot generate productivity insights",
            "Run data ingestion: python -m src.ingestion",
            "warning"
        )


# ============================================================
# MANUFACTURING & PRODUCTION
# ============================================================
elif page == "🏭 Manufacturing & Production":
    st.header("Manufacturing & Production Analytics")
    st.caption("Source: UCI Garment Employee Productivity Dataset (Bangladesh factory, 2015) — NOT MAS internal data")
    
    try:
        df = load_garment()
        s = productivity_summary(df)
        
        # KPI Row
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Records", f"{s['records']:,}")
        c2.metric("Mean Actual Productivity", f"{s['mean_actual_pct']:.1f}%")
        c3.metric("Mean Targeted Productivity", f"{s['mean_targeted_pct']:.1f}%")
        c4.metric("Avg Gap (Actual - Target)", f"{s['gap_pct']:+.1f} pp", delta_color="inverse" if s['gap_pct'] < 0 else "normal")
        c5.metric("Std Dev", f"{s['std_actual_pct']:.1f}%")
        c6.metric("Departments", df["department"].nunique())
        
        st.markdown("---")
        
        # Chart Grid
        tabs = st.tabs(["Trends", "Distributions", "Relationships", "Comparisons", "Time Patterns"])
        
        with tabs[0]:
            col1, col2 = st.columns(2)
            with col1:
                fig = productivity_trend_chart(df, height=400)
                chart_container(fig, "Daily Actual vs Targeted Productivity", "UCI Dataset", "2015")
            with col2:
                fig = quarterly_productivity_chart(df, height=400)
                chart_container(fig, "Quarterly Productivity: Actual vs Targeted", "UCI Dataset", "2015")
        
        with tabs[1]:
            col1, col2 = st.columns(2)
            with col1:
                fig = productivity_distribution_chart(df, height=400)
                chart_container(fig, "Distribution of Actual Productivity", "UCI Dataset", "2015")
            with col2:
                fig = productivity_box_plot(df, height=400)
                chart_container(fig, "Productivity Variation by Department", "UCI Dataset", "2015")
        
        with tabs[2]:
            col1, col2 = st.columns(2)
            with col1:
                fig = overtime_vs_productivity_chart(df, height=400)
                chart_container(fig, "Relationship Between Overtime and Productivity", "UCI Dataset", "2015")
            with col2:
                fig = incentive_vs_productivity_chart(df, height=400)
                chart_container(fig, "Relationship Between Financial Incentive and Productivity", "UCI Dataset", "2015")
            
            col3, col4 = st.columns(2)
            with col3:
                fig = wip_vs_productivity_chart(df, height=400)
                chart_container(fig, "Work in Progress vs Actual Productivity", "UCI Dataset", "2015")
            with col4:
                fig = smv_vs_productivity_chart(df, height=400)
                chart_container(fig, "Standard Minute Value vs Productivity", "UCI Dataset", "2015")
            
            col5, col6 = st.columns(2)
            with col5:
                fig = workers_vs_productivity_chart(df, height=400)
                chart_container(fig, "Number of Workers vs Actual Productivity", "UCI Dataset", "2015")
            with col6:
                fig = idle_time_chart(df, height=400)
                chart_container(fig, "Idle Time vs Actual Productivity", "UCI Dataset", "2015")
        
        with tabs[3]:
            col1, col2 = st.columns(2)
            with col1:
                fig = productivity_by_department_chart(df, height=400)
                chart_container(fig, "Average Productivity by Department", "UCI Dataset", "2015")
            with col2:
                fig = productivity_by_team_chart(df, height=400)
                chart_container(fig, "Top 15 Production Teams by Average Productivity", "UCI Dataset", "2015")
            
            col3, col4 = st.columns(2)
            with col3:
                fig = style_change_chart(df, height=400)
                chart_container(fig, "Productivity Distribution by Number of Style Changes", "UCI Dataset", "2015")
            with col4:
                fig = correlation_heatmap_chart(df, height=450)
                chart_container(fig, "Correlation Between Manufacturing Variables", "UCI Dataset", "2015")
        
        with tabs[4]:
            col1, col2 = st.columns(2)
            with col1:
                fig = day_of_week_chart(df, height=400)
                chart_container(fig, "Average Productivity by Day of Week", "UCI Dataset", "2015")
            with col2:
                # Monthly trend using percentage columns
                monthly = df.groupby(df["date"].dt.month).agg(
                    actual_pct=("actual_productivity_pct", "mean"),
                    targeted_pct=("targeted_productivity_pct", "mean"),
                ).reset_index()
                monthly["month_name"] = monthly["date"].apply(lambda m: pd.Timestamp(2024, m, 1).strftime("%b"))
                from app.components.charts import dual_axis_chart
                fig = dual_axis_chart(
                    monthly, "month_name", "actual_pct", "targeted_pct",
                    "Monthly Productivity Trend",
                    "Actual Productivity (%)", "Targeted Productivity (%)",
                    height=400
                )
                fig.update_layout(xaxis_title="Month")
                chart_container(fig, "Monthly Productivity Trend", "UCI Dataset", "2015")
        
        # Data Table (expandable)
        with st.expander("📋 Detailed Data Table"):
            # Show with display names
            display_df = df[[
                "date", "quarter", "department", "day", "team",
                "targeted_productivity_pct", "actual_productivity_pct", "productivity_gap_pct",
                "smv", "wip", "over_time", "incentive", "idle_time", "idle_men",
                "no_of_style_change", "no_of_workers"
            ]].copy()
            display_df.columns = [
                "Production Date", "Production Period", "Department", "Day of Week", "Production Team",
                "Targeted Productivity (%)", "Actual Productivity (%)", "Gap (pp)",
                "SMV (min)", "WIP", "Overtime (min)", "Incentive (BDT)", "Idle Time (min)", "Idle Workers",
                "Style Changes", "Workers"
            ]
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
    except (FileNotFoundError, ValueError, OSError) as e:
        empty_state(f"Manufacturing data unavailable: {e}")


# ============================================================
# DATA GOVERNANCE & QUALITY
# ============================================================
elif page == "📋 Data Governance & Quality":
    render_data_governance_dashboard()


# ============================================================
# DATA SECURITY & PROTECTION
# ============================================================
elif page == "🔒 Data Security & Protection":
    render_data_security_dashboard()


# ============================================================
# DECISION SUPPORT CENTRE
# ============================================================
elif page == "🎯 Decision Support Centre":
    render_decision_support_centre()


# ============================================================
# DATA EXPLORER
# ============================================================
elif page == "📁 Data Explorer":
    st.header("Data Explorer")
    st.caption("Dataset inventory, quality profiles, and sample data from verified sources")
    
    reg = read_registry()
    reg_df = pd.DataFrame(reg)
    st.subheader("Dataset Registry")
    st.dataframe(reg_df, use_container_width=True, hide_index=True)
    
    try:
        df = load_garment()
        st.markdown("---")
        st.subheader("Garment Productivity Dataset — Sample & Quality")
        
        col1, col2 = st.columns(2)
        with col1:
            st.write("**Sample Records (first 20)**")
            # Display with proper column names
            display_cols = {
                "date": "Production Date",
                "quarter": "Production Period",
                "department": "Department",
                "day": "Day of Week",
                "team": "Production Team",
                "targeted_productivity_pct": "Targeted Productivity (%)",
                "actual_productivity_pct": "Actual Productivity (%)",
                "productivity_gap_pct": "Gap (pp)",
                "smv": "SMV (min)",
                "wip": "WIP",
                "over_time": "Overtime (min)",
                "incentive": "Incentive (BDT)",
                "idle_time": "Idle Time (min)",
                "idle_men": "Idle Workers",
                "no_of_style_change": "Style Changes",
                "no_of_workers": "Workers",
            }
            sample_df = df[list(display_cols.keys())].head(20).copy()
            sample_df.columns = [display_cols[c] for c in sample_df.columns]
            st.dataframe(sample_df, use_container_width=True, hide_index=True)
        with col2:
            st.write("**Missing Value Summary**")
            miss = missing_summary(df)
            st.dataframe(miss, use_container_width=True, hide_index=True)
        
        st.write("**Data Quality Score:**", f"{basic_quality_score(df):.1%}")
        st.write("**Shape:**", df.shape)
        st.write("**Date Range:**", df["date"].min().strftime("%Y-%m-%d"), "to", df["date"].max().strftime("%Y-%m-%d"))
        st.write("**Departments:**", sorted(df["department"].unique().tolist()))
        st.write("**Teams:**", sorted([f"Team {int(t)}" for t in df["team"].unique()]))
        
    except (FileNotFoundError, ValueError, OSError) as e:
        st.warning(f"Dataset not loaded: {e}")


# ============================================================
# ML MODELS
# ============================================================
elif page == "🤖 ML Models":
    st.header("ML Model Performance")
    st.caption("Manufacturing productivity prediction — trained on UCI garment dataset (Bangladesh, 2015)")
    
    import json
    from pathlib import Path
    
    model_path = Path("models/evaluation/manufacturing_results.json")
    if model_path.exists():
        data = json.loads(model_path.read_text())
        best = data.get("best", "Unknown")
        results = data.get("results", {})
        validation = data.get("validation", "Unknown")
        
        st.success(f"Best Model: **{best.replace('_', ' ').title()}** (selected via {validation})")
        
        # Model comparison chart
        from departments.manufacturing import model_comparison_chart_manufacturing
        fig = model_comparison_chart_manufacturing(results, height=350)
        chart_container(fig, "Model Comparison (Holdout R²)", "Manufacturing ML Pipeline", "GroupKFold CV + Chronological Holdout")
        
        # Detailed results table
        st.subheader("Detailed Evaluation Metrics")
        results_df = pd.DataFrame(results).T
        st.dataframe(results_df, use_container_width=True)
        
        # Validation methodology
        st.markdown("---")
        section_header("Validation Methodology")
        st.markdown("""
        - **Data Split**: Chronological by week — earlier 80% weeks for training, later 20% for holdout
        - **Model Selection**: GroupKFold (5 folds, grouped by week) on training data only — mean CV R²
        - **Holdout Evaluation**: Selected model evaluated **once** on untouched holdout weeks
        - **Baseline**: DummyRegressor (mean strategy) included for comparison
        - **No Data Leakage**: Holdout performance never used for model selection
        - **Limitation**: Dataset from single Bangladesh factory (2015) — not MAS Sri Lanka data
        """)
        
        # Prediction vs Actual (if model exists)
        model_file = Path("models/trained/manufacturing_productivity.joblib")
        if model_file.exists():
            import joblib
            model = joblib.load(model_file)
            from departments.manufacturing.ml import _week_split
            from src.preprocessing import clean_garment
            df = clean_garment(load_garment())
            train_df, test_df, _, _ = _week_split(df)
            
            from departments.manufacturing.ml import CAT, NUM
            X_test = test_df[NUM + CAT]
            y_test = test_df["actual_productivity"]
            y_pred = model.predict(X_test)
            
            col1, col2 = st.columns(2)
            with col1:
                from departments.manufacturing import (
                    prediction_vs_actual_chart_manufacturing,
                )
                fig = prediction_vs_actual_chart_manufacturing(y_test.values, y_pred, height=350)
                chart_container(fig, "Predicted vs Actual Productivity (Holdout)", "Trained Model", "Holdout Weeks")
            with col2:
                from departments.manufacturing import residual_chart_manufacturing
                fig = residual_chart_manufacturing(y_test.values, y_pred, height=350)
                chart_container(fig, "Residual Distribution (Holdout)", "Trained Model", "Holdout Weeks")
            
            # Feature importance
            from departments.manufacturing import feature_importance_chart_manufacturing
            fig = feature_importance_chart_manufacturing(model, NUM + CAT, height=400)
            if fig.data:
                chart_container(fig, "Feature Importance (Random Forest)", "Trained Model", "Training Data")
    else:
        empty_state("No trained model found. Run: python -m departments.manufacturing.ml")


# ============================================================
# ABOUT & METHODOLOGY
# ============================================================
elif page == "ℹ️ About & Methodology":
    st.header("About & Methodology")
    
    st.markdown("""
    ### Sri Lanka Apparel Intelligence Platform
    
    **Independent research & portfolio project** — Not commissioned, endorsed, or affiliated with MAS Holdings.
    
    ### Objectives
    - Demonstrate enterprise-grade data science, ML, data engineering, and BI capabilities
    - Analyse genuine Sri Lankan apparel industry, manufacturing, workforce, financial, and sustainability data
    - Show how an apparel manufacturing organisation could use analytics for decision-making
    - Maintain strict data integrity: no synthetic data, no fabricated KPIs, no false attributions
    
    ### Six Departmental Modules
    1. **Manufacturing & Production** — UCI Garment Productivity Dataset (Bangladesh, 2015)
    2. **Quality Assurance** — Pending: AITEX/DME fabric defect datasets (access verification needed)
    3. **Supply Chain & Trade** — Pending: UN Comtrade HS 61/62, Sri Lanka EDB (API key required)
    4. **Human Resources** — Pending: ILOSTAT, World Bank Enterprise Survey (registration required)
    5. **Finance & Business Performance** — Pending: CSE disclosures, public annual reports
    6. **Sustainability & Energy** — Pending: MAS Impact Reports, Sri Lanka energy statistics
    
    ### Data Integrity Principles
    - Only genuine, traceable datasets from legitimate sources
    - Every KPI has traceable source, reporting period, and unit
    - Empty states shown where data unavailable — no fabricated charts
    - Clear distinction: national statistics ≠ company data ≠ factory data
    - Dataset registry documents provenance, licence, acquisition status
    
    ### Machine Learning Methodology
    - Chronological week-based split (earlier weeks → training, later weeks → holdout)
    - GroupKFold CV on training data only for model selection
    - Single holdout evaluation of selected model
    - DummyRegressor baseline included
    - No data leakage: holdout never used for selection
    
    ### Technology Stack
    - **Backend**: Python, Pandas, NumPy, Scikit-learn, XGBoost, DuckDB
    - **Dashboard**: Streamlit, Plotly
    - **API**: FastAPI (optional)
    - **Quality**: Ruff, Pytest, Type hints
    - **Environment**: Local-first, Windows, 8GB RAM, CPU-only
    
    ### Security & Governance
    - Data Governance dashboard: inventory, quality, freshness, lineage, controls
    - Data Security dashboard: dependency audit, secret scan, gitignore check, sensitivity classification
    - No credentials, API keys, or restricted data in repository
    - .gitignore excludes raw data, models, environments, secrets
    
    ### Limitations
    - Only 1 of 6 departments has verified data (Manufacturing)
    - Manufacturing data from Bangladesh factory, not Sri Lanka or MAS
    - Single time period (2015), single factory — limited generalisability
    - No automated data refresh pipeline
    - ML model not transferable to MAS operations
    - Supply chain, HR, finance, sustainability, quality dashboards show acquisition status only
    
    ### Author
    Abdhurrahman Ashfar — [GitHub](https://github.com/abdhurrahmanashfar)
    
    ### Repository
    https://github.com/abdhurrahmanashfar/sri-lanka-apparel-intelligence
    
    ### Disclaimer
    This is an independent research and portfolio project. MAS Holdings has not commissioned, endorsed, or approved it. 
    Publicly available reports are used only as published sources. No confidential or internal company data is used.
    """)