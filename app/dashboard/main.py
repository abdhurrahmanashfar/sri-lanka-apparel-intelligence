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

page = st.sidebar.radio("Navigation", [
    "📊 Executive Overview",
    "🏭 Manufacturing & Production",
    "🔍 Quality Assurance",
    "🚚 Supply Chain & Trade",
    "👥 Human Resources",
    "💰 Finance & Business Performance",
    "🌱 Sustainability & Energy",
    "📋 Data Governance & Quality",
    "🔒 Data Security & Protection",
    "🎯 Decision Support Centre",
    "📁 Data Explorer",
    "🤖 ML Models",
    "ℹ️ About & Methodology",
])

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
    
    reg = read_registry()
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
        c2.metric("Mean Actual Productivity", f"{s['mean_actual']:.1%}")
        c3.metric("Mean Targeted", f"{s['mean_targeted']:.1%}")
        c4.metric("Avg Gap (Actual - Target)", f"{s['gap']:+.2%}", delta_color="inverse" if s['gap'] < 0 else "normal")
    else:
        c1.metric("Garment Records", "—")
        c2.metric("Mean Actual Productivity", "—")
        c3.metric("Mean Targeted", "—")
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
            chart_container(fig, "Daily Productivity Trend", source="UCI Garment Productivity Dataset", period="2015")
        with col2:
            fig = productivity_by_department_chart(df, height=350)
            chart_container(fig, "Productivity by Department", source="UCI Garment Productivity Dataset", period="2015")
        
        col3, col4 = st.columns(2)
        with col3:
            fig = productivity_distribution_chart(df, height=350)
            chart_container(fig, "Productivity Distribution", source="UCI Garment Productivity Dataset", period="2015")
        with col4:
            fig = productivity_by_team_chart(df, height=350)
            chart_container(fig, "Top 15 Teams by Productivity", source="UCI Garment Productivity Dataset", period="2015")
        
        # Additional charts
        col5, col6 = st.columns(2)
        with col5:
            fig = quarterly_productivity_chart(df, height=350)
            chart_container(fig, "Quarterly Productivity", source="UCI Garment Productivity Dataset", period="2015")
        with col6:
            fig = day_of_week_chart(df, height=350)
            chart_container(fig, "Productivity by Day of Week", source="UCI Garment Productivity Dataset", period="2015")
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
        recent = df_sorted.tail(100)["actual_productivity"].mean()
        earlier = df_sorted.head(100)["actual_productivity"].mean()
        pct_change = (recent - earlier) / earlier * 100 if earlier != 0 else 0
        
        insight_card(
            "Productivity Trend",
            f"{pct_change:+.1f}% change (recent vs early period)",
            f"Recent 100 records: {recent:.1%} | Early 100 records: {earlier:.1%} | Source: UCI Dataset | Limitation: Single factory, Bangladesh 2015",
            "success" if pct_change > 0 else "warning"
        )
        
        # Department gap
        dept_perf = df.groupby("department")["actual_productivity"].mean()
        gap = dept_perf.max() - dept_perf.min()
        insight_card(
            "Department Performance Gap",
            f"{gap:.1%} between best and worst department",
            f"Best: {dept_perf.idxmax()} ({dept_perf.max():.1%}) | Worst: {dept_perf.idxmin()} ({dept_perf.min():.1%}) | Investigate process differences",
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
        c2.metric("Mean Actual", f"{s['mean_actual']:.1%}")
        c3.metric("Mean Targeted", f"{s['mean_targeted']:.1%}")
        c4.metric("Avg Gap", f"{s['gap']:+.2%}", delta_color="inverse" if s['gap'] < 0 else "normal")
        c5.metric("Std Dev", f"{s['std_actual']:.3f}")
        c6.metric("Departments", df["department"].nunique())
        
        st.markdown("---")
        
        # Chart Grid
        tabs = st.tabs(["Trends", "Distributions", "Relationships", "Comparisons", "Time Patterns"])
        
        with tabs[0]:
            col1, col2 = st.columns(2)
            with col1:
                fig = productivity_trend_chart(df, height=400)
                chart_container(fig, "Daily Productivity: Actual vs Target", "UCI Dataset", "2015")
            with col2:
                fig = quarterly_productivity_chart(df, height=400)
                chart_container(fig, "Quarterly Productivity Comparison", "UCI Dataset", "2015")
        
        with tabs[1]:
            col1, col2 = st.columns(2)
            with col1:
                fig = productivity_distribution_chart(df, height=400)
                chart_container(fig, "Productivity Distribution", "UCI Dataset", "2015")
            with col2:
                fig = productivity_box_plot(df, height=400)
                chart_container(fig, "Productivity by Department (Box Plot)", "UCI Dataset", "2015")
        
        with tabs[2]:
            col1, col2 = st.columns(2)
            with col1:
                fig = overtime_vs_productivity_chart(df, height=400)
                chart_container(fig, "Overtime vs Productivity", "UCI Dataset", "2015")
            with col2:
                fig = incentive_vs_productivity_chart(df, height=400)
                chart_container(fig, "Incentive vs Productivity", "UCI Dataset", "2015")
            
            col3, col4 = st.columns(2)
            with col3:
                fig = wip_vs_productivity_chart(df, height=400)
                chart_container(fig, "WIP vs Productivity", "UCI Dataset", "2015")
            with col4:
                fig = smv_vs_productivity_chart(df, height=400)
                chart_container(fig, "SMV vs Productivity", "UCI Dataset", "2015")
            
            col5, col6 = st.columns(2)
            with col5:
                fig = workers_vs_productivity_chart(df, height=400)
                chart_container(fig, "Team Size vs Productivity", "UCI Dataset", "2015")
            with col6:
                fig = idle_time_chart(df, height=400)
                chart_container(fig, "Idle Time vs Productivity", "UCI Dataset", "2015")
        
        with tabs[3]:
            col1, col2 = st.columns(2)
            with col1:
                fig = productivity_by_department_chart(df, height=400)
                chart_container(fig, "Mean Productivity by Department", "UCI Dataset", "2015")
            with col2:
                fig = productivity_by_team_chart(df, height=400)
                chart_container(fig, "Top 15 Teams by Productivity", "UCI Dataset", "2015")
            
            col3, col4 = st.columns(2)
            with col3:
                fig = style_change_chart(df, height=400)
                chart_container(fig, "Style Changes Impact", "UCI Dataset", "2015")
            with col4:
                fig = correlation_heatmap_chart(df, height=450)
                chart_container(fig, "Feature Correlation Matrix", "UCI Dataset", "2015")
        
        with tabs[4]:
            col1, col2 = st.columns(2)
            with col1:
                fig = day_of_week_chart(df, height=400)
                chart_container(fig, "Productivity by Day of Week", "UCI Dataset", "2015")
            with col2:
                # Monthly trend
                df["month"] = df["date"].dt.month
                monthly = df.groupby("month").agg(
                    actual=("actual_productivity", "mean"),
                    targeted=("targeted_productivity", "mean"),
                ).reset_index()
                from app.components.charts import dual_axis_chart
                fig = dual_axis_chart(monthly, "month", "actual", "targeted", "Monthly Productivity Trend", "Actual", "Targeted", height=400)
                chart_container(fig, "Monthly Productivity Trend", "UCI Dataset", "2015")
        
        # Data Table (expandable)
        with st.expander("📋 Detailed Data Table"):
            st.dataframe(df, use_container_width=True, hide_index=True)
        
    except (FileNotFoundError, ValueError, OSError) as e:
        empty_state(f"Manufacturing data unavailable: {e}")


# ============================================================
# QUALITY ASSURANCE
# ============================================================
elif page == "🔍 Quality Assurance":
    st.header("Quality Assurance & Defect Detection")
    
    from src.dataset_registry import read_registry
    reg = read_registry()
    quality_ds = [r for r in reg if "quality" in r.get("intended_use", "").lower() or "defect" in r.get("dataset_name", "").lower() or "fabric" in r.get("dataset_name", "").lower()]
    
    if quality_ds:
        ds = quality_ds[0]
        st.info(f"**Dataset:** {ds['dataset_name']} | **Status:** {ds['acquisition_status']} | **Source:** {ds['publisher']} | **Licence:** {ds['licence']}")
        
        if ds["acquisition_status"] == "VERIFIED_DOWNLOADED":
            st.success("Dataset acquired. Implement defect classification visualisations here.")
            # Placeholder for actual quality charts
            empty_state("Quality defect classification charts will appear here once image dataset is processed.")
        else:
            empty_state(
                f"Dataset not yet acquired. Status: {ds['acquisition_status']}. "
                f"Source: {ds['source_url']}. "
                f"Restrictions: {ds['restrictions']}",
                icon="🔬"
            )
    else:
        empty_state(
            "No verified fabric defect dataset acquired yet. "
            "Investigated sources: AITEX Fabric Image Database, DME Fabric Defect Detection Dataset. "
            "Access and reuse rights require verification.",
            icon="🔬"
        )
    
    # Acquisition status for all quality-related datasets
    st.markdown("---")
    section_header("Quality Dataset Acquisition Status")
    quality_related = [r for r in reg if any(kw in r.get("dataset_name", "").lower() for kw in ["fabric", "defect", "quality", "textile", "aitex", "dme"])]
    if quality_related:
        st.dataframe(pd.DataFrame(quality_related)[["dataset_id", "dataset_name", "publisher", "acquisition_status", "licence", "restrictions"]], use_container_width=True, hide_index=True)


# ============================================================
# SUPPLY CHAIN & TRADE
# ============================================================
elif page == "🚚 Supply Chain & Trade":
    st.header("Supply Chain & Export Intelligence")
    
    from src.dataset_registry import read_registry
    reg = read_registry()
    sc_ds = [r for r in reg if "supply" in r.get("intended_use", "").lower() or "trade" in r.get("intended_use", "").lower() or "export" in r.get("intended_use", "").lower() or "comtrade" in r.get("dataset_id", "").lower()]
    
    if sc_ds:
        for ds in sc_ds:
            with st.expander(f"📦 {ds['dataset_name']} — {ds['acquisition_status']}"):
                st.write(f"**Publisher:** {ds['publisher']}")
                st.write(f"**Source:** {ds['source_url']}")
                st.write(f"**Licence:** {ds['licence']}")
                st.write(f"**Restrictions:** {ds['restrictions']}")
                st.write(f"**Intended Use:** {ds['intended_use']}")
                if ds["acquisition_status"] == "VERIFIED_LISTED_DOWNLOAD_UNCONFIRMED":
                    st.warning("Download not yet verified. Requires UN Comtrade API key registration.")
    else:
        empty_state(
            "No verified supply chain trade dataset acquired. "
            "Target sources: UN Comtrade (HS 61/62), Sri Lanka Export Development Board, Dept of Census & Statistics. "
            "UN Comtrade requires free API key registration.",
            icon="🚚"
        )
    
    st.markdown("---")
    section_header("Planned Supply Chain Analyses")
    st.markdown("""
    Once genuine trade data is acquired, this dashboard will provide:
    - **Apparel export value trends** (HS 61 knitted, HS 62 woven) — time series
    - **Top export destinations** — ranked horizontal bar chart
    - **Export market composition** — donut chart by country
    - **Product category analysis** — grouped bars by HS sub-heading
    - **Export concentration** — Herfindahl-Hirschman Index
    - **Historical forecasting** — with explicit forecast region (if sufficient observations)
    - **Currency & unit transparency** — USD, reporting period, classification
    """)


# ============================================================
# HUMAN RESOURCES
# ============================================================
elif page == "👥 Human Resources":
    st.header("Human Resources & Workforce Analytics")
    
    from src.dataset_registry import read_registry
    reg = read_registry()
    hr_ds = [r for r in reg if "hr" in r.get("intended_use", "").lower() or "workforce" in r.get("intended_use", "").lower() or "labour" in r.get("intended_use", "").lower() or "employment" in r.get("intended_use", "").lower() or "ilostat" in r.get("dataset_id", "").lower() or "enterprise" in r.get("dataset_id", "").lower()]
    
    if hr_ds:
        for ds in hr_ds:
            with st.expander(f"👥 {ds['dataset_name']} — {ds['acquisition_status']}"):
                st.write(f"**Publisher:** {ds['publisher']}")
                st.write(f"**Source:** {ds['source_url']}")
                st.write(f"**Licence:** {ds['licence']}")
                st.write(f"**Restrictions:** {ds['restrictions']}")
                st.write(f"**Intended Use:** {ds['intended_use']}")
    else:
        empty_state(
            "No verified workforce dataset acquired. "
            "Target sources: ILOSTAT (public API), World Bank Enterprise Survey Sri Lanka (registration required), "
            "Sri Lanka Dept of Census & Statistics. ILOSTAT bulk download available without registration.",
            icon="👥"
        )
    
    st.markdown("---")
    section_header("Planned HR Analyses")
    st.markdown("""
    Once genuine workforce data is acquired:
    - **Employment trends** — line chart by year
    - **Employment by economic activity** — horizontal bar (ISIC categories)
    - **Gender composition** — stacked bar or donut where available
    - **Labour force participation** — time series
    - **Industry-level comparisons** — apparel vs other sectors
    - **Wage indicators** — where published
    - **Clear distinction** — national stats vs enterprise survey vs company reports
    """)


# ============================================================
# FINANCE & BUSINESS PERFORMANCE
# ============================================================
elif page == "💰 Finance & Business Performance":
    st.header("Financial & Business Performance Analytics")
    
    from src.dataset_registry import read_registry
    reg = read_registry()
    fin_ds = [r for r in reg if "finance" in r.get("intended_use", "").lower() or "financial" in r.get("intended_use", "").lower() or "cse" in r.get("dataset_id", "").lower() or "annual" in r.get("dataset_name", "").lower()]
    
    if fin_ds:
        for ds in fin_ds:
            with st.expander(f"💰 {ds['dataset_name']} — {ds['acquisition_status']}"):
                st.write(f"**Publisher:** {ds['publisher']}")
                st.write(f"**Source:** {ds['source_url']}")
                st.write(f"**Licence:** {ds['licence']}")
                st.write(f"**Restrictions:** {ds['restrictions']}")
    else:
        empty_state(
            "No verified financial dataset acquired. "
            "Target sources: Colombo Stock Exchange company disclosures, public annual reports, "
            "World Bank Enterprise Survey financial indicators. "
            "Must clearly identify company, accounting period, currency, and consolidation status.",
            icon="💰"
        )
    
    st.markdown("---")
    section_header("Planned Financial Analyses")
    st.markdown("""
    Once genuine financial data is acquired:
    - **Revenue trends** — line chart by company/year
    - **Operating margin comparison** — grouped bar
    - **Financial ratio analysis** — profitability, liquidity, leverage
    - **Year-on-year growth** — waterfall or grouped bars
    - **Cash flow trends** — where available
    - **Company comparisons** — only for comparable statements
    - **Currency & period labels** — on every chart
    """)


# ============================================================
# SUSTAINABILITY & ENERGY
# ============================================================
elif page == "🌱 Sustainability & Energy":
    st.header("Sustainability & Energy Intelligence")
    
    from src.dataset_registry import read_registry
    reg = read_registry()
    sus_ds = [r for r in reg if "sustain" in r.get("intended_use", "").lower() or "energy" in r.get("intended_use", "").lower() or "impact" in r.get("dataset_name", "").lower() or "mas" in r.get("publisher", "").lower()]
    
    if sus_ds:
        for ds in sus_ds:
            with st.expander(f"🌱 {ds['dataset_name']} — {ds['acquisition_status']}"):
                st.write(f"**Publisher:** {ds['publisher']}")
                st.write(f"**Source:** {ds['source_url']}")
                st.write(f"**Licence:** {ds['licence']}")
                st.write(f"**Restrictions:** {ds['restrictions']}")
                st.write(f"**Intended Use:** {ds['intended_use']}")
    else:
        empty_state(
            "No verified sustainability dataset acquired. "
            "Target sources: MAS Holdings public Impact Reports, Sri Lanka energy statistics, "
            "World Bank environmental indicators. "
            "Must preserve MAS reporting periods, metric definitions, units, and publication references.",
            icon="🌱"
        )
    
    st.markdown("---")
    section_header("Planned Sustainability Analyses")
    st.markdown("""
    Once genuine sustainability data is acquired:
    - **Renewable energy %** — KPI card + trend
    - **Electricity/water consumption** — line charts
    - **Waste generation & treatment** — stacked bar
    - **Carbon emissions** — trend (scope 1/2/3 where disclosed)
    - **Renewable vs non-renewable** — composition chart
    - **Target vs actual** — where MAS publishes targets
    - **Clear units & periods** — kWh, m³, tonnes CO₂e, FY
    """)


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
            st.dataframe(df.head(20), use_container_width=True, hide_index=True)
        with col2:
            st.write("**Missing Value Summary**")
            miss = missing_summary(df)
            st.dataframe(miss, use_container_width=True, hide_index=True)
        
        st.write("**Data Quality Score:**", f"{basic_quality_score(df):.1%}")
        st.write("**Shape:**", df.shape)
        st.write("**Date Range:**", df["date"].min(), "to", df["date"].max())
        st.write("**Departments:**", df["department"].unique().tolist())
        st.write("**Teams:**", sorted(df["team"].unique().tolist()))
        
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
        st.mark("""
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
                chart_container(fig, "Predicted vs Actual (Holdout)", "Trained Model", "Holdout Weeks")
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

