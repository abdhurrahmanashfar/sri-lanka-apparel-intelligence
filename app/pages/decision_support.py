"""Decision Support Centre module."""

import pandas as pd

from app.theme import (
    THEME,
    empty_state,
    inject_theme,
    insight_card,
    section_header,
)
from src.config import DATA_INTERIM
from src.preprocessing import clean_garment


def load_garment_data() -> pd.DataFrame:
    """Load and clean garment productivity data."""
    path = DATA_INTERIM / "garment_productivity.parquet"
    if path.exists():
        return clean_garment(pd.read_parquet(path))
    return pd.DataFrame()


def generate_manufacturing_insights(df: pd.DataFrame) -> list[dict]:
    """Generate deterministic insights from manufacturing data."""
    insights = []
    
    if df.empty:
        return insights
    
    # Overall productivity trend
    df_sorted = df.sort_values("date")
    recent = df_sorted.tail(100)["actual_productivity"].mean()
    earlier = df_sorted.head(100)["actual_productivity"].mean()
    pct_change = (recent - earlier) / earlier * 100 if earlier != 0 else 0
    
    insights.append({
        "title": "Productivity Trend",
        "finding": f"Recent productivity ({recent:.2%}) vs early period ({earlier:.2%})",
        "metric": f"{pct_change:+.1f}% change",
        "detail": f"Mean actual productivity shifted by {pct_change:+.1f}% between first and last 100 records.",
        "source": "UCI Garment Productivity Dataset",
        "confidence": "Medium - limited time span, single factory",
        "type": "success" if pct_change > 0 else ("warning" if pct_change < -5 else "info"),
    })
    
    # Department comparison
    dept_perf = df.groupby("department")["actual_productivity"].mean().sort_values()
    best_dept = dept_perf.index[-1]
    worst_dept = dept_perf.index[0]
    gap = dept_perf.iloc[-1] - dept_perf.iloc[0]
    
    insights.append({
        "title": "Department Performance Gap",
        "finding": f"{best_dept.title()} ({dept_perf.iloc[-1]:.2%}) outperforms {worst_dept.title()} ({dept_perf.iloc[0]:.2%})",
        "metric": f"{gap:.2%} gap",
        "detail": f"Largest inter-department productivity difference is {gap:.2%}. Investigate process differences.",
        "source": "UCI Garment Productivity Dataset",
        "confidence": "High - direct measurement",
        "type": "warning",
    })
    
    # Team outliers
    team_perf = df.groupby("team")["actual_productivity"].mean()
    q1, q3 = team_perf.quantile(0.25), team_perf.quantile(0.75)
    iqr = q3 - q1
    outliers_low = team_perf[team_perf < q1 - 1.5 * iqr]
    team_perf[team_perf > q3 + 1.5 * iqr]
    
    if len(outliers_low) > 0:
        insights.append({
            "title": "Low-Performing Teams Detected",
            "finding": f"{len(outliers_low)} team(s) more than 1.5 IQR below Q1",
            "metric": f"Lowest: {outliers_low.min():.2%}",
            "detail": f"Teams {list(outliers_low.index)} show statistically low productivity. Review team composition, training, or process assignment.",
            "source": "UCI Garment Productivity Dataset",
            "confidence": "Medium - statistical outlier detection",
            "type": "danger",
        })
    
    # Overtime vs productivity correlation
    if "over_time" in df.columns and df["over_time"].notna().any():
        corr = df[["over_time", "actual_productivity"]].corr().iloc[0, 1]
        insights.append({
            "title": "Overtime-Productivity Relationship",
            "finding": f"Correlation: {corr:.3f}",
            "metric": "Weak negative" if corr < -0.1 else ("Weak positive" if corr > 0.1 else "Negligible"),
            "detail": f"Overtime shows {'negative' if corr < 0 else 'positive'} correlation with productivity (r={corr:.3f}). Consider workload optimisation.",
            "source": "UCI Garment Productivity Dataset",
            "confidence": "Low - correlation only, not causation",
            "type": "info",
        })
    
    # Incentive effectiveness
    if "incentive" in df.columns and df["incentive"].notna().any():
        high_inc = df[df["incentive"] > df["incentive"].median()]["actual_productivity"].mean()
        low_inc = df[df["incentive"] <= df["incentive"].median()]["actual_productivity"].mean()
        diff = high_inc - low_inc
        insights.append({
            "title": "Incentive Impact",
            "finding": f"High incentive: {high_inc:.2%} vs Low incentive: {low_inc:.2%}",
            "metric": f"{diff:+.2%} difference",
            "detail": f"Teams with above-median incentives show {diff:+.2%} productivity difference. Correlation does not prove causation.",
            "source": "UCI Garment Productivity Dataset",
            "confidence": "Low - observational only",
            "type": "info",
        })
    
    # Data freshness
    from src.dataset_registry import read_registry
    reg = read_registry()
    garment_reg = [r for r in reg if r.get("dataset_id") == "uci_garment_productivity"]
    if garment_reg:
        ret_date = garment_reg[0].get("retrieval_date", "Unknown")
        insights.append({
            "title": "Dataset Currency",
            "finding": f"Garment dataset last retrieved: {ret_date}",
            "metric": "Single retrieval",
            "detail": "Dataset retrieved once. No automated refresh schedule. Consider periodic re-verification of source availability.",
            "source": "Dataset Registry",
            "confidence": "High - documented retrieval",
            "type": "warning",
        })
    
    return insights


def generate_cross_domain_insights() -> list[dict]:
    """Generate insights from registry and cross-domain analysis."""
    insights = []
    from src.dataset_registry import read_registry
    reg = read_registry()
    
    if not reg:
        return insights
    
    df = pd.DataFrame(reg)
    total = len(df)
    downloaded = (df["acquisition_status"] == "VERIFIED_DOWNLOADED").sum()
    restricted = (df["acquisition_status"] == "VERIFIED_ACCESS_RESTRICTED").sum()
    pending = (df["acquisition_status"] == "VERIFIED_LISTED_DOWNLOAD_UNCONFIRMED").sum()
    
    insights.append({
        "title": "Data Coverage Gap",
        "finding": f"Only {downloaded}/{total} datasets downloaded; {restricted} restricted, {pending} pending",
        "metric": f"{downloaded/total*100:.0f}% coverage",
        "detail": "Majority of planned datasets not yet acquired. Supply chain, HR, finance and sustainability dashboards show empty states.",
        "source": "Dataset Registry",
        "confidence": "High - documented status",
        "type": "warning",
    })
    
    # License concentration
    licence_counts = df["licence"].value_counts()
    if len(licence_counts) > 0:
        top_licence = licence_counts.index[0]
        insights.append({
            "title": "License Concentration",
            "finding": f"Most datasets use: {top_licence}",
            "metric": f"{licence_counts.iloc[0]}/{total} datasets",
            "detail": "License concentration may limit redistribution rights. Verify each licence before sharing processed outputs.",
            "source": "Dataset Registry",
            "confidence": "High - documented licences",
            "type": "info",
        })
    
    return insights


def render_decision_support_centre():
    """Render the Decision Support Centre page."""
    import streamlit as st
    
    inject_theme()
    st.title("Decision Support Centre")
    st.caption("Data-driven insights for management decision-making — derived from genuine acquired data only")
    
    df = load_garment_data()
    
    # Manufacturing Insights
    section_header("Manufacturing Insights", "Automated analysis of genuine garment productivity data")
    
    mfg_insights = generate_manufacturing_insights(df)
    if mfg_insights:
        for ins in mfg_insights:
            insight_card(
                ins["title"],
                f"{ins['metric']} | {ins['finding']}",
                f"{ins['detail']} | Source: {ins['source']} | Confidence: {ins['confidence']}",
                ins["type"]
            )
    else:
        empty_state("No manufacturing data loaded. Run data ingestion first.")
    
    st.markdown("---")
    
    # Cross-Domain Insights
    section_header("Cross-Domain & Governance Insights", "Platform-wide observations from dataset registry and acquisition status")
    
    cross_insights = generate_cross_domain_insights()
    for ins in cross_insights:
        insight_card(
            ins["title"],
            f"{ins['metric']} | {ins['finding']}",
            f"{ins['detail']} | Source: {ins['source']} | Confidence: {ins['confidence']}",
            ins["type"]
        )
    
    st.markdown("---")
    
    # Model Performance Insights
    section_header("ML Model Insights", "Manufacturing productivity prediction model assessment")
    
    import json
    from pathlib import Path
    model_path = Path("models/evaluation/manufacturing_results.json")
    if model_path.exists():
        data = json.loads(model_path.read_text())
        best = data.get("best", "Unknown")
        results = data.get("results", {})
        
        if best in results:
            best_res = results[best]
            r2 = best_res.get("holdout_r2", 0)
            mae = best_res.get("holdout_mae", 0)
            cv_r2 = best_res.get("cv_r2_mean", 0)
            
            insight_card(
                f"Best Model: {best.replace('_', ' ').title()}",
                f"Holdout R²: {r2:.3f} | MAE: {mae:.3f} | CV R²: {cv_r2:.3f}",
                f"Model selected via GroupKFold CV on training weeks only. Evaluated once on untouched chronological holdout. "
                f"Dummy baseline R²: {best_res.get('dummy_holdout_r2', 'N/A')}. "
                f"Limitation: Single factory, Bangladesh data — not MAS Sri Lanka operations.",
                "success" if r2 > 0.3 else ("warning" if r2 > 0 else "danger")
            )
        
        # Model comparison insight
        model_r2s = {k: v.get("holdout_r2", v.get("cv_r2_mean", -999)) for k, v in results.items() if k != "dummy_mean"}
        if model_r2s:
            sorted_models = sorted(model_r2s.items(), key=lambda x: x[1], reverse=True)
            insight_card(
                "Model Ranking",
                f"1st: {sorted_models[0][0]} ({sorted_models[0][1]:.3f})",
                f"Models compared: {', '.join([f'{m} ({r:.3f})' for m, r in sorted_models])}. "
                f"Random Forest selected on CV performance. Holdout R² lower than CV suggests some overfitting or distribution shift.",
                "info"
            )
    else:
        empty_state("No trained model found. Run: python -m departments.manufacturing.ml")
    
    st.markdown("---")
    
    # Recommended Investigations
    section_header("Recommended Investigations", "Prioritised follow-up actions based on data evidence")
    
    investigations = [
        {
            "priority": "High",
            "action": "Acquire supply chain trade data (UN Comtrade API)",
            "rationale": "Supply chain dashboard completely empty. UN Comtrade provides HS 61/62 apparel trade data for Sri Lanka.",
            "effort": "Medium - requires API key registration",
        },
        {
            "priority": "High",
            "action": "Obtain ILOSTAT Sri Lanka workforce data",
            "rationale": "HR dashboard empty. ILOSTAT provides employment by sector, gender, age — no registration required for bulk download.",
            "effort": "Low - public CSV/API available",
        },
        {
            "priority": "Medium",
            "action": "Download MAS Impact Report sustainability data",
            "rationale": "Sustainability dashboard empty. MAS publishes annual impact reports with energy, water, waste, emissions data.",
            "effort": "Low - manual extraction from PDF",
        },
        {
            "priority": "Medium",
            "action": "Collect public company financial statements (CSE)",
            "rationale": "Finance dashboard empty. Colombo Stock Exchange publishes annual reports for listed apparel companies.",
            "effort": "Medium - manual collection from multiple sources",
        },
        {
            "priority": "Low",
            "action": "Evaluate textile defect image datasets (AITEX/DME)",
            "rationale": "Quality dashboard empty. Research datasets exist but require access verification and reuse rights confirmation.",
            "effort": "High - access negotiation, image processing pipeline",
        },
    ]
    
    for inv in investigations:
        badge_color = {"High": THEME.danger, "Medium": THEME.warning, "Low": THEME.info}[inv["priority"]]
        st.markdown(f'''
        <div style="border-left: 4px solid {badge_color}; padding: 12px 16px; margin-bottom: 8px; background: white; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <strong>{inv["action"]}</strong>
                <span style="background: {badge_color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">{inv["priority"]} Priority</span>
            </div>
            <div style="color: #616161; font-size: 13px; margin-top: 4px;">{inv["rationale"]}</div>
            <div style="color: #757575; font-size: 12px; margin-top: 2px;">Effort: {inv["effort"]}</div>
        </div>
        ''', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Data Limitations Summary
    section_header("Critical Data Limitations", "Must-read constraints before making decisions")
    
    limitations = [
        "🇧🇩 **Geographic mismatch**: Garment productivity data is from a Bangladesh factory, not Sri Lanka or MAS.",
        "🏭 **Single-factory scope**: 1,197 records from one facility — not representative of industry or company.",
        "📅 **Limited time span**: Data covers 2015 only — no multi-year trends possible.",
        "❌ **No MAS internal data**: Zero proprietary MAS Holdings operational data used or accessed.",
        "📊 **Missing domains**: 5 of 6 departments have no verified data — dashboards show acquisition status only.",
        "🔄 **No automated refresh**: All datasets retrieved once; no scheduled updates or change detection.",
        "⚖️ **License restrictions**: Some datasets (World Bank microdata) prohibit redistribution of raw data.",
        "🎯 **Model applicability**: Trained model predicts Bangladesh factory productivity — not transferable to MAS Sri Lanka.",
    ]
    
    for lim in limitations:
        st.markdown(f"- {lim}")

