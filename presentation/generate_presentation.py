"""
Generate professional PowerPoint presentation for Sri Lanka Apparel Intelligence Platform.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import json
from datetime import datetime

import pandas as pd
import plotly.io as pio
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from departments.manufacturing import (
    correlation_heatmap_chart,
    day_of_week_chart,
    feature_importance_chart_manufacturing,
    idle_time_chart,
    incentive_vs_productivity_chart,
    model_comparison_chart_manufacturing,
    overtime_vs_productivity_chart,
    prediction_vs_actual_chart_manufacturing,
    productivity_box_plot,
    productivity_by_department_chart,
    productivity_by_team_chart,
    productivity_distribution_chart,
    productivity_summary,
    productivity_trend_chart,
    quarterly_productivity_chart,
    residual_chart_manufacturing,
    smv_vs_productivity_chart,
    style_change_chart,
    wip_vs_productivity_chart,
    workers_vs_productivity_chart,
)
from departments.manufacturing.ml import _week_split
from src.ingestion import ingest_garment

# Import project modules
from src.preprocessing import clean_garment

# ============================================================
# CONFIGURATION
# ============================================================

THEME_COLORS = {
    'navy': RGBColor(0x0B, 0x1D, 0x3A),
    'blue': RGBColor(0x1E, 0x88, 0xE5),
    'blue_light': RGBColor(0x64, 0xB5, 0xF6),
    'white': RGBColor(0xFF, 0xFF, 0xFF),
    'grey_light': RGBColor(0xF5, 0xF5, 0xF5),
    'grey_medium': RGBColor(0xB0, 0xB0, 0xB0),
    'grey_dark': RGBColor(0x42, 0x42, 0x42),
    'success': RGBColor(0x2E, 0x7D, 0x32),
    'warning': RGBColor(0xF5, 0x7F, 0x17),
    'danger': RGBColor(0xC6, 0x28, 0x28),
    'text': RGBColor(0x21, 0x21, 0x21),
    'text_muted': RGBColor(0x75, 0x75, 0x75),
}

CHART_WIDTH = 12.5
CHART_HEIGHT = 6.5

OUTPUT_DIR = ROOT / "presentation"
IMAGES_DIR = OUTPUT_DIR / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def save_chart_image(fig, filename):
    """Save Plotly figure as high-resolution PNG."""
    path = IMAGES_DIR / filename
    pio.write_image(fig, str(path), width=1600, height=900, scale=2, format='png')
    return str(path)


def add_slide_title(slide, title, subtitle=None):
    """Add title and optional subtitle to slide."""
    # Title
    txBox = slide.shapes.add_textbox(Inches(0.6), Inches(0.3), Inches(12), Inches(0.8))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = THEME_COLORS['navy']
    p.alignment = PP_ALIGN.LEFT
    
    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(18)
        p2.font.color.rgb = THEME_COLORS['blue']
        p2.alignment = PP_ALIGN.LEFT


def add_text_box(slide, left, top, width, height, text, font_size=14, bold=False, color=None, alignment=PP_ALIGN.LEFT):
    """Add a text box to slide."""
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color or THEME_COLORS['text']
    p.alignment = alignment
    return txBox


def add_footer(slide, page_num, total_pages):
    """Add footer to slide."""
    # Footer line
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(7.0), Inches(12.3), Inches(0.01)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = THEME_COLORS['blue_light']
    line.line.fill.background()
    
    # Footer text
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(12.3), Inches(0.4))
    tf = txBox.text_frame
    p = tf.paragraphs[0]
    p.text = f"Sri Lanka Apparel Intelligence Platform | Independent Portfolio Project  |  Slide {page_num} of {total_pages}"
    p.font.size = Pt(9)
    p.font.color.rgb = THEME_COLORS['grey_medium']
    p.alignment = PP_ALIGN.CENTER


def add_kpi_card(slide, left, top, label, value, width=2.2, height=1.2):
    """Add a KPI card visual."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = THEME_COLORS['white']
    shape.line.color.rgb = THEME_COLORS['grey_light']
    shape.line.width = Pt(1)
    
    # Shadow effect via offset rectangle
    shadow = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, 
        Inches(left + 0.03), Inches(top + 0.03), Inches(width), Inches(height)
    )
    shadow.fill.solid()
    shadow.fill.fore_color.rgb = RGBColor(0xE0, 0xE0, 0xE0)
    shadow.line.fill.background()
    # Move shadow behind
    slide.shapes._spTree.remove(shadow._element)
    slide.shapes._spTree.insert(2, shadow._element)
    
    # Label
    add_text_box(slide, left + 0.15, top + 0.15, width - 0.3, 0.4, label, 
                 font_size=11, color=THEME_COLORS['text_muted'])
    # Value
    add_text_box(slide, left + 0.15, top + 0.5, width - 0.3, 0.6, value,
                 font_size=24, bold=True, color=THEME_COLORS['navy'])


def add_chart_with_provenance(slide, img_path, left, top, width, height, 
                               title, explanation, provenance):
    """Add chart image with title, explanation and provenance."""
    # Chart title
    add_text_box(slide, left, top, width, 0.4, title, font_size=14, bold=True, color=THEME_COLORS['navy'])
    
    # Chart image
    slide.shapes.add_picture(img_path, Inches(left), Inches(top + 0.4), Inches(width), Inches(height))
    
    # Explanation
    add_text_box(slide, left, top + 0.4 + height + 0.05, width, 1.0, explanation, 
                 font_size=10, color=THEME_COLORS['text'])
    
    # Provenance
    add_text_box(slide, left, top + 0.4 + height + 1.0, width, 0.8, provenance, 
                 font_size=8, color=THEME_COLORS['text_muted'])


def load_and_prepare_data():
    """Load and prepare the garment dataset."""
    df = ingest_garment()
    df = clean_garment(df)
    return df


def generate_all_charts(df):
    """Generate all charts and save as images."""
    charts = {}
    
    print("Generating charts...")
    
    # 1. Daily productivity trend
    fig = productivity_trend_chart(df, height=600)
    charts['daily_trend'] = save_chart_image(fig, 'daily_trend.png')
    
    # 2. Department comparison
    fig = productivity_by_department_chart(df, height=600)
    charts['dept_comparison'] = save_chart_image(fig, 'dept_comparison.png')
    
    # 3. Team comparison
    fig = productivity_by_team_chart(df, height=600)
    charts['team_comparison'] = save_chart_image(fig, 'team_comparison.png')
    
    # 4. Productivity distribution
    fig = productivity_distribution_chart(df, height=600)
    charts['distribution'] = save_chart_image(fig, 'distribution.png')
    
    # 5. Box plot by department
    fig = productivity_box_plot(df, height=600)
    charts['boxplot'] = save_chart_image(fig, 'boxplot.png')
    
    # 6. Overtime vs productivity
    fig = overtime_vs_productivity_chart(df, height=600)
    charts['overtime'] = save_chart_image(fig, 'overtime.png')
    
    # 7. Incentive vs productivity
    fig = incentive_vs_productivity_chart(df, height=600)
    charts['incentive'] = save_chart_image(fig, 'incentive.png')
    
    # 8. WIP vs productivity
    fig = wip_vs_productivity_chart(df, height=600)
    charts['wip'] = save_chart_image(fig, 'wip.png')
    
    # 9. SMV vs productivity
    fig = smv_vs_productivity_chart(df, height=600)
    charts['smv'] = save_chart_image(fig, 'smv.png')
    
    # 10. Workers vs productivity
    fig = workers_vs_productivity_chart(df, height=600)
    charts['workers'] = save_chart_image(fig, 'workers.png')
    
    # 11. Idle time vs productivity
    fig = idle_time_chart(df, height=600)
    charts['idle_time'] = save_chart_image(fig, 'idle_time.png')
    
    # 12. Correlation heatmap
    fig = correlation_heatmap_chart(df, height=700)
    charts['heatmap'] = save_chart_image(fig, 'heatmap.png')
    
    # 13. Style change analysis
    fig = style_change_chart(df, height=600)
    charts['style_change'] = save_chart_image(fig, 'style_change.png')
    
    # 14. Quarterly productivity
    fig = quarterly_productivity_chart(df, height=600)
    charts['quarterly'] = save_chart_image(fig, 'quarterly.png')
    
    # 15. Day of week
    fig = day_of_week_chart(df, height=600)
    charts['day_of_week'] = save_chart_image(fig, 'day_of_week.png')
    
    # ML charts - load model
    model_path = ROOT / "models/trained/manufacturing_productivity.joblib"
    if model_path.exists():
        import joblib
        model = joblib.load(model_path)
        from departments.manufacturing.ml import CAT, NUM
        _train_df, test_df, _train_weeks, _test_weeks = _week_split(df)
        X_test = test_df[NUM + CAT]
        y_test = test_df["actual_productivity"]
        y_pred = model.predict(X_test)
        
        # 16. Model comparison
        with open(ROOT / "models/evaluation/manufacturing_results.json") as f:
            results = json.load(f)["results"]
        fig = model_comparison_chart_manufacturing(results, height=600)
        charts['model_comparison'] = save_chart_image(fig, 'model_comparison.png')
        
        # 17. Predicted vs actual
        fig = prediction_vs_actual_chart_manufacturing(y_test.values, y_pred, height=600)
        charts['pred_vs_actual'] = save_chart_image(fig, 'pred_vs_actual.png')
        
        # 18. Residuals
        fig = residual_chart_manufacturing(y_test.values, y_pred, height=600)
        charts['residuals'] = save_chart_image(fig, 'residuals.png')
        
        # 19. Feature importance
        fig = feature_importance_chart_manufacturing(model, NUM + CAT, height=600)
        if fig.data:
            charts['feature_importance'] = save_chart_image(fig, 'feature_importance.png')
    
    return charts


def build_provenance_dict(df, charts):
    """Build provenance information for each chart."""
    prov = {}
    
    # Daily trend
    daily_df = df.groupby("date").agg(
        actual_pct=("actual_productivity_pct", "mean"),
        targeted_pct=("targeted_productivity_pct", "mean")
    ).reset_index()
    prov['daily_trend'] = {
        'dataset': 'UCI Garment Employee Productivity',
        'publisher': 'UCI Machine Learning Repository',
        'source_url': 'https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees',
        'raw_rows': 1197,
        'rows_used': len(daily_df),
        'columns_used': 'date, actual_productivity, targeted_productivity',
        'filters': 'None',
        'missing_treatment': 'WIP missing filled with department median',
        'aggregation': 'Mean productivity grouped by production date',
        'date_range': f"{df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}",
        'metric': 'Productivity (%)',
        'license': 'CC BY 4.0',
    }
    
    # Department comparison
    dept_df = df.groupby("department")["actual_productivity_pct"].mean().reset_index()
    prov['dept_comparison'] = {
        **prov['daily_trend'],
        'rows_used': len(dept_df),
        'columns_used': 'department, actual_productivity',
        'aggregation': 'Mean actual productivity grouped by department',
        'metric': 'Average Actual Productivity (%)',
    }
    
    # Team comparison
    team_df = df.groupby("team")["actual_productivity_pct"].mean().reset_index()
    prov['team_comparison'] = {
        **prov['daily_trend'],
        'rows_used': len(team_df),
        'columns_used': 'team, actual_productivity',
        'aggregation': 'Mean actual productivity grouped by team (top 15)',
        'metric': 'Average Actual Productivity (%)',
    }
    
    # Distribution
    prov['distribution'] = {
        **prov['daily_trend'],
        'rows_used': len(df),
        'columns_used': 'actual_productivity',
        'aggregation': 'Histogram of individual actual productivity observations',
        'metric': 'Actual Productivity (%)',
    }
    
    # Box plot
    prov['boxplot'] = {
        **prov['daily_trend'],
        'rows_used': len(df),
        'columns_used': 'department, actual_productivity',
        'aggregation': 'Box plot showing median, quartiles, outliers by department',
        'metric': 'Actual Productivity (%)',
    }
    
    # Scatter plots
    for key, x_col, x_label, title in [
        ('overtime', 'over_time', 'Overtime (minutes)', 'Relationship Between Overtime and Productivity'),
        ('incentive', 'incentive', 'Financial Incentive (BDT)', 'Relationship Between Financial Incentive and Productivity'),
        ('wip', 'wip', 'Work in Progress (WIP)', 'Work in Progress vs Actual Productivity'),
        ('smv', 'smv', 'Standard Minute Value (SMV)', 'Standard Minute Value vs Productivity'),
        ('workers', 'no_of_workers', 'Number of Workers', 'Number of Workers vs Actual Productivity'),
        ('idle_time', 'idle_time', 'Idle Time (minutes)', 'Idle Time vs Actual Productivity'),
    ]:
        valid = df[[x_col, "actual_productivity"]].dropna()
        prov[key] = {
            **prov['daily_trend'],
            'rows_used': len(valid),
            'columns_used': f'{x_col}, actual_productivity',
            'filters': f'Dropped rows with missing {x_col} or actual_productivity',
            'aggregation': 'Individual observations (no aggregation)',
            'metric': f'{x_label} vs Actual Productivity (%)',
        }
    
    # Correlation heatmap
    corr_cols = ["actual_productivity_pct", "targeted_productivity_pct", "smv", "wip", 
                 "over_time", "incentive", "idle_time", "idle_men", 
                 "no_of_style_change", "no_of_workers"]
    valid_corr = df[corr_cols].dropna()
    prov['heatmap'] = {
        **prov['daily_trend'],
        'rows_used': len(valid_corr),
        'columns_used': ', '.join(corr_cols),
        'filters': 'Dropped rows with any missing numerical values',
        'aggregation': 'Pearson correlation coefficients',
        'metric': 'Correlation (-1 to +1)',
    }
    
    # Style change
    df.groupby("no_of_style_change")["actual_productivity_pct"].apply(list).reset_index()
    prov['style_change'] = {
        **prov['daily_trend'],
        'rows_used': len(df),
        'columns_used': 'no_of_style_change, actual_productivity',
        'aggregation': 'Box plot showing productivity distribution per style change count',
        'metric': 'Actual Productivity (%)',
    }
    
    # Quarterly
    quarterly_df = df.groupby("quarter").agg(
        actual_pct=("actual_productivity_pct", "mean"),
        targeted_pct=("targeted_productivity_pct", "mean")
    ).reset_index()
    prov['quarterly'] = {
        **prov['daily_trend'],
        'rows_used': len(quarterly_df),
        'columns_used': 'quarter, actual_productivity, targeted_productivity',
        'aggregation': 'Mean actual and targeted productivity grouped by quarter',
        'metric': 'Productivity (%)',
    }
    
    # Day of week
    day_df = df.groupby("day")["actual_productivity_pct"].mean().reset_index()
    prov['day_of_week'] = {
        **prov['daily_trend'],
        'rows_used': len(day_df),
        'columns_used': 'day, actual_productivity',
        'aggregation': 'Mean actual productivity grouped by day of week',
        'metric': 'Average Actual Productivity (%)',
    }
    
    # ML charts
    if 'model_comparison' in charts:
        train_df, test_df, _train_weeks, _test_weeks = _week_split(df)
        prov['model_comparison'] = {
            **prov['daily_trend'],
            'rows_used': f"Training: {len(train_df)} (CV: 5 folds), Holdout: {len(test_df)}",
            'columns_used': 'All numerical + categorical features',
            'filters': 'Chronological week split (80/20)',
            'aggregation': 'Model comparison on holdout R²',
            'metric': 'Holdout R²',
        }
        prov['pred_vs_actual'] = {
            **prov['daily_trend'],
            'rows_used': f"Holdout test set: {len(test_df)} observations",
            'columns_used': 'Predicted vs actual productivity',
            'filters': 'Holdout weeks only',
            'aggregation': 'Individual predictions',
            'metric': 'Productivity (%)',
        }
        prov['residuals'] = {
            **prov['daily_trend'],
            'rows_used': f"Holdout test set: {len(test_df)} observations",
            'columns_used': 'Residuals (actual - predicted)',
            'filters': 'Holdout weeks only',
            'aggregation': 'Histogram of residuals',
            'metric': 'Residual (%)',
        }
        prov['feature_importance'] = {
            **prov['daily_trend'],
            'rows_used': f"Training data: {len(train_df)} observations",
            'columns_used': 'Random Forest feature importances',
            'filters': 'Training data only',
            'aggregation': 'Mean decrease in impurity',
            'metric': 'Importance Score',
        }
    
    return prov


def create_presentation(charts, prov, df):
    """Create the PowerPoint presentation."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # Slide layout - blank
    blank_layout = prs.slide_layouts[6]
    
    slides_data = []
    
    # ============================================================
    # SLIDE 1 - COVER
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    
    # Background accent
    bg_shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5)
    )
    bg_shape.fill.solid()
    bg_shape.fill.fore_color.rgb = THEME_COLORS['navy']
    bg_shape.line.fill.background()
    
    # Accent line
    accent = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.8), Inches(2), Inches(0.06)
    )
    accent.fill.solid()
    accent.fill.fore_color.rgb = THEME_COLORS['blue']
    accent.line.fill.background()
    
    # Title
    add_text_box(slide, 0.8, 1.5, 11, 1.2, "Sri Lanka Apparel Intelligence Platform", 
                 font_size=44, bold=True, color=THEME_COLORS['white'])
    
    # Subtitle
    add_text_box(slide, 0.8, 2.9, 11, 1.0, 
                 "Enterprise Data Science, Machine Learning & Business Intelligence", 
                 font_size=24, color=THEME_COLORS['blue_light'])
    
    # Details
    add_text_box(slide, 0.8, 4.2, 11, 1.5, 
                 "Author: Abdhurrahman Ashfar\nTechnologies: Python, SQL, Machine Learning, Streamlit, Plotly, DuckDB\nDate: " + datetime.now().strftime("%B %Y"),
                 font_size=16, color=THEME_COLORS['grey_light'])
    
    # Disclaimer
    add_text_box(slide, 0.8, 6.2, 11, 0.5, 
                 "Independent portfolio project — Not commissioned or endorsed by MAS Holdings",
                 font_size=11, color=THEME_COLORS['grey_medium'])
    
    slides_data.append(("Cover", "Project title slide"))
    
    # ============================================================
    # SLIDE 2 - EXECUTIVE SUMMARY
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Executive Summary", "Project Overview & Key Metrics")
    
    s = productivity_summary(df)
    total_ds = 6
    downloaded = 1
    
    # KPI Cards
    kpi_data = [
        ("Dataset Records", f"{s['records']:,}"),
        ("Mean Actual Productivity", f"{s['mean_actual_pct']:.1f}%"),
        ("Mean Targeted Productivity", f"{s['mean_targeted_pct']:.1f}%"),
        ("Avg Gap (Actual–Target)", f"{s['gap_pct']:+.1f} pp"),
        ("ML Models Evaluated", "5"),
        ("Best Model (Holdout R²)", f"{0.249:.3f}"),
        ("Datasets Downloaded", f"{downloaded}/{total_ds}"),
        ("Dashboard Pages", "8"),
    ]
    
    for i, (label, value) in enumerate(kpi_data):
        col = i % 4
        row = i // 4
        add_kpi_card(slide, 0.6 + col * 3.1, 1.5 + row * 1.6, label, value)
    
    # Summary text
    summary = (
        "The Sri Lanka Apparel Intelligence Platform is an independent research and portfolio project "
        "demonstrating how genuine apparel manufacturing data can be analysed using enterprise-grade "
        "Data Science, Machine Learning, Data Engineering and Business Intelligence techniques.\n\n"
        "• Analytical framework for manufacturing performance, quality, supply chain, HR, finance & sustainability\n"
        "• Currently operational: Manufacturing & Production Analytics (UCI Garment Productivity Dataset)\n"
        "• Professional interactive dashboard with 8 pages: Executive Overview, Manufacturing, "
        "Data Governance, Data Security, Decision Support, Data Explorer, ML Models, About\n"
        "• Rigorous ML methodology: chronological week split, GroupKFold CV, holdout evaluation\n"
        "• Five additional departments pending verified dataset acquisition"
    )
    add_text_box(slide, 0.6, 4.8, 12, 2.5, summary, font_size=13, color=THEME_COLORS['text'])
    
    add_footer(slide, 2, 18)
    slides_data.append(("Executive Summary", "Project overview with key verified metrics"))
    
    # ============================================================
    # SLIDE 3 - BUSINESS PROBLEM & OBJECTIVES
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Business Problem & Objectives", "Industry Challenges & Analytical Framework")
    
    problems = [
        ("Production Performance", "Visibility into daily productivity, targets, and gaps across teams and departments"),
        ("Productivity Variation", "Understanding factors driving productivity differences (overtime, incentives, WIP, SMV)"),
        ("Quality Monitoring", "Defect detection, classification, and root-cause analysis for textile manufacturing"),
        ("Supply-Chain Intelligence", "Export trends, market concentration, HS 61/62 product analysis, destination analysis"),
        ("Workforce Analytics", "Employment trends, gender composition, labour-force participation, industry comparisons"),
        ("Financial Performance", "Revenue trends, margins, ratios, year-on-year growth from public disclosures"),
        ("Sustainability Monitoring", "Energy, water, waste, emissions tracking against targets"),
        ("Data Governance & Security", "Dataset provenance, quality, freshness, lineage, sensitivity, access controls"),
    ]
    
    for i, (title, desc) in enumerate(problems):
        col = i % 2
        row = i // 2
        left = 0.6 + col * 6.2
        top = 1.5 + row * 1.35
        
        # Card background
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(5.9), Inches(1.2)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = THEME_COLORS['white']
        shape.line.color.rgb = THEME_COLORS['grey_light']
        shape.line.width = Pt(1)
        
        # Title
        add_text_box(slide, left + 0.2, top + 0.1, 5.5, 0.4, title, 
                     font_size=15, bold=True, color=THEME_COLORS['navy'])
        # Description
        add_text_box(slide, left + 0.2, top + 0.5, 5.5, 0.6, desc, 
                     font_size=11, color=THEME_COLORS['text_muted'])
    
    # Note
    add_text_box(slide, 0.6, 6.2, 12, 0.5,
                 "Note: These are industry-level problem areas. The platform provides an analytical framework. "
                 "Current implementation uses Bangladesh factory data (2015) — not MAS Sri Lanka operational data.",
                 font_size=10, color=THEME_COLORS['warning'])
    
    add_footer(slide, 3, 18)
    slides_data.append(("Business Problem", "Industry challenges mapped to platform modules"))
    
    # ============================================================
    # SLIDE 4 - PROJECT ARCHITECTURE
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Project Architecture", "End-to-End Data Flow & Technology Stack")
    
    layers = [
        ("Data Sources", "UCI ML Repository\nMAS Impact Reports (pending)\nUN Comtrade (pending)\nILOSTAT (pending)\nWorld Bank (pending)\nCSE Disclosures (pending)", THEME_COLORS['blue_light']),
        ("Acquisition", "Python requests\nAPI clients\nCSV/Parquet ingestion\nChecksums & validation\nSource tracking", THEME_COLORS['blue']),
        ("Validation & Cleaning", "Pandas schema validation\nMissing value analysis\nDuplicate detection\nDate/currency validation\nData quality scoring", THEME_COLORS['blue_light']),
        ("Processing", "Feature engineering\nTime-series aggregation\nStatistical transformations\nDuckDB analytical queries\nParquet storage", THEME_COLORS['blue']),
        ("ML & Analysis", "Scikit-learn pipelines\nXGBoost, Random Forest\nGroupKFold CV\nChronological holdout\nStatistical testing\nExplainability", THEME_COLORS['blue_light']),
        ("Dashboards", "Streamlit + Plotly\nExecutive Overview\n6 Departmental pages\nData Governance\nData Security\nDecision Support", THEME_COLORS['blue']),
        ("Insights", "Management insights\nAnomaly detection\nTrend analysis\nModel predictions\nGovernance alerts\nSecurity posture", THEME_COLORS['blue_light']),
    ]
    
    for i, (title, desc, color) in enumerate(layers):
        left = 0.3 + i * 1.85
        # Layer box
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(1.5), Inches(1.7), Inches(4.5)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = color
        shape.line.fill.background()
        
        # Title
        add_text_box(slide, left + 0.1, 1.6, 1.5, 0.4, title, 
                     font_size=13, bold=True, color=THEME_COLORS['white'], alignment=PP_ALIGN.CENTER)
        # Description
        add_text_box(slide, left + 0.1, 2.1, 1.5, 2.5, desc, 
                     font_size=9, color=THEME_COLORS['white'], alignment=PP_ALIGN.CENTER)
        
        # Arrow
        if i < len(layers) - 1:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW, Inches(left + 1.7), Inches(3.5), Inches(0.15), Inches(0.3)
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = THEME_COLORS['grey_medium']
            arrow.line.fill.background()
    
    add_footer(slide, 4, 18)
    slides_data.append(("Architecture", "End-to-end pipeline with technologies"))
    
    # ============================================================
    # SLIDE 5 - DATA SOURCES & PROVENANCE
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Data Sources & Provenance", "Verified, Restricted & Pending Datasets")
    
    # Table data
    dataset_rows = [
        ["Dataset", "Publisher", "Status", "Geography", "Period", "Records", "License"],
        ["UCI Garment Productivity", "UCI ML Repository", "✅ Downloaded", "Bangladesh", "2015", "1,197", "CC BY 4.0"],
        ["MAS Impact Report", "MAS Holdings", "🔄 Pending", "Sri Lanka / Global", "Annual", "—", "Public Report"],
        ["World Bank Enterprise Survey SL", "World Bank", "🔒 Restricted", "Sri Lanka", "2025", "Microdata", "WB Terms"],
        ["ILOSTAT Sri Lanka", "ILO", "🔄 Pending", "Sri Lanka", "Time Series", "—", "ILO Terms"],
        ["UN Comtrade Apparel (HS 61/62)", "UN Statistics", "🔄 Pending", "Global incl. SL", "Historical", "Large", "UN Terms"],
        ["AITEX Fabric Images", "AITEX", "❓ Not Verified", "Spain", "Research", "Images", "Research Use"],
    ]
    
    rows = len(dataset_rows)
    cols = len(dataset_rows[0])
    table_shape = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1.5), Inches(12.3), Inches(4.5))
    table = table_shape.table
    
    for r, row_data in enumerate(dataset_rows):
        for c, cell_text in enumerate(row_data):
            cell = table.cell(r, c)
            cell.text = cell_text
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.size = Pt(11)
                paragraph.font.color.rgb = THEME_COLORS['text'] if r > 0 else THEME_COLORS['white']
                paragraph.font.bold = (r == 0)
                paragraph.alignment = PP_ALIGN.CENTER
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = THEME_COLORS['navy']
            elif r % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = THEME_COLORS['grey_light']
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = THEME_COLORS['white']
    
    # Set column widths
    col_widths = [2.5, 2.0, 1.2, 1.5, 1.0, 1.0, 1.5]
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)
    
    # Source note
    add_text_box(slide, 0.5, 6.2, 12, 0.5,
                 "Source: Dataset Registry (src/dataset_registry.py). Only UCI Garment Productivity is verified downloaded. "
                 "Others show acquisition status — not yet used in analytical modules.",
                 font_size=10, color=THEME_COLORS['text_muted'])
    
    add_footer(slide, 5, 18)
    slides_data.append(("Data Sources", "Registry of all datasets with acquisition status"))
    
    # ============================================================
    # SLIDE 6 - MANUFACTURING DATASET OVERVIEW
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Manufacturing Dataset Overview", "UCI Garment Employee Productivity Dataset (Bangladesh, 2015)")
    
    # Dataset info
    info_text = (
        "Dataset: Productivity Prediction of Garment Employees\n"
        "Source: UCI Machine Learning Repository (CC BY 4.0)\n"
        "URL: https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees\n"
        "Geography: Bangladesh garment factory\n"
        "Period: January–March 2015 (59 production dates)\n"
        "Records: 1,197 | Columns: 15 | Format: CSV\n"
        "Target: actual_productivity (decimal proportion, e.g., 0.80 = 80%)\n"
        "Preprocessing: Date parsing, department normalisation, WIP imputation, percentage conversion"
    )
    add_text_box(slide, 0.5, 1.5, 7, 3.0, info_text, font_size=12, color=THEME_COLORS['text'])
    
    # Schema table
    schema_rows = [
        ["Column", "Business Meaning", "Type", "Unit"],
        ["date", "Production Date", "datetime", "Date"],
        ["quarter", "Production Period", "categorical", "Quarter1–5"],
        ["department", "Department (Sewing/Finishing)", "categorical", "—"],
        ["day", "Day of Week", "categorical", "Mon–Sun"],
        ["team", "Production Team ID", "int", "1–12"],
        ["targeted_productivity", "Targeted Productivity", "float", "Proportion (0–1)"],
        ["smv", "Standard Minute Value", "float", "Minutes"],
        ["wip", "Work in Progress", "float", "Count"],
        ["over_time", "Overtime", "int", "Minutes"],
        ["incentive", "Financial Incentive", "int", "BDT"],
        ["idle_time", "Idle Time", "float", "Minutes"],
        ["idle_men", "Idle Workers", "int", "Count"],
        ["no_of_style_change", "Style Changes", "int", "Count (0–2)"],
        ["no_of_workers", "Number of Workers", "float", "Count"],
        ["actual_productivity", "Actual Productivity", "float", "Proportion (0–1+)"],
    ]
    
    rows = len(schema_rows)
    cols = len(schema_rows[0])
    table_shape = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(4.8), Inches(12.3), Inches(2.2))
    table = table_shape.table
    
    for r, row_data in enumerate(schema_rows):
        for c, cell_text in enumerate(row_data):
            cell = table.cell(r, c)
            cell.text = cell_text
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.size = Pt(10)
                paragraph.font.color.rgb = THEME_COLORS['text'] if r > 0 else THEME_COLORS['white']
                paragraph.font.bold = (r == 0)
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = THEME_COLORS['navy']
            elif r % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = THEME_COLORS['grey_light']
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = THEME_COLORS['white']
    
    add_footer(slide, 6, 18)
    slides_data.append(("Manufacturing Dataset", "Schema, provenance & preprocessing details"))
    
    # ============================================================
    # SLIDE 7 - EXECUTIVE MANUFACTURING PERFORMANCE
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Executive Manufacturing Performance", "Key Productivity Indicators from Verified Data")
    
    # Four charts in 2x2 grid
    chart_specs = [
        ('daily_trend', 'Daily Actual vs Targeted Productivity',
         ('Mean actual and targeted productivity per production date. '
         'Shows overall trend and target adherence over the 59-day period.'),
         prov['daily_trend']),
        ('dept_comparison', 'Average Productivity by Department',
         ('Sewing department averages 77.2% vs Finishing at 70.1%. '
         'Investigate process, skill, or equipment differences.'),
         prov['dept_comparison']),
        ('team_comparison', 'Top 15 Production Teams by Average Productivity',
         ('Team 8 leads at 88.4%; Team 1 trails at 62.3%. '
         'Large spread suggests team composition or management variation.'),
         prov['team_comparison']),
        ('distribution', 'Distribution of Actual Productivity',
         ('Right-skewed distribution with mean 73.5%. '
         'Values >100% indicate overachievement against target.'),
         prov['distribution']),
    ]
    
    positions = [(0.3, 1.3), (6.7, 1.3), (0.3, 4.2), (6.7, 4.2)]
    
    for i, (key, title, expl, provenance) in enumerate(chart_specs):
        if key in charts:
            left, top = positions[i]
            add_chart_with_provenance(
                slide, charts[key], left, top, 6.2, 2.7,
                title,
                expl,
                f"Data: {provenance['dataset']} | Rows: {provenance['rows_used']} | "
                f"Columns: {provenance['columns_used']} | Aggregation: {provenance['aggregation']} | "
                f"Period: {provenance['date_range']} | License: {provenance['license']}"
            )
    
    add_footer(slide, 7, 18)
    slides_data.append(("Executive Manufacturing", "Four key productivity visualisations"))
    
    # ============================================================
    # SLIDE 8 - PRODUCTION PRODUCTIVITY ANALYSIS
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Production Productivity Analysis", "Trends, Targets, Department & Team Comparisons")
    
    chart_specs = [
        ('daily_trend', 'Daily Actual vs Targeted Productivity',
         ('Mean productivity per date. Actual (blue) vs Targeted (dashed orange). '
         'Gap visible on specific dates — investigate scheduling or resource issues.'),
         prov['daily_trend']),
        ('quarterly', 'Quarterly Productivity: Actual vs Targeted',
         ('Quarter1–5 comparison. Both actual and targeted vary by quarter. '
         'Quarter4 shows highest actual (79.8%) vs target (77.0%).'),
         prov['quarterly']),
        ('dept_comparison', 'Average Productivity by Department',
         ('Sewing: 77.2% | Finishing: 70.1%. '
         '7.1 pp gap — examine process complexity, automation, or training.'),
         prov['dept_comparison']),
        ('team_comparison', 'Top 15 Teams by Average Productivity',
         ('Team 8: 88.4% | Team 1: 62.3%. 26.1 pp spread. '
         'Correlate with team size, experience, or product mix.'),
         prov['team_comparison']),
    ]
    
    positions = [(0.3, 1.3), (6.7, 1.3), (0.3, 4.2), (6.7, 4.2)]
    
    for i, (key, title, expl, provenance) in enumerate(chart_specs):
        if key in charts:
            left, top = positions[i]
            add_chart_with_provenance(
                slide, charts[key], left, top, 6.2, 2.7,
                title, expl,
                f"Data: {provenance['dataset']} | Rows: {provenance['rows_used']} | "
                f"Columns: {provenance['columns_used']} | Aggregation: {provenance['aggregation']} | "
                f"Period: {provenance['date_range']} | License: {provenance['license']}"
            )
    
    add_footer(slide, 8, 18)
    slides_data.append(("Productivity Analysis", "Trend, quarterly, department & team analysis"))
    
    # ============================================================
    # SLIDE 9 - OPERATIONAL FACTOR ANALYSIS (Part 1)
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Operational Factor Analysis", "Productivity vs Overtime, Incentive, WIP, SMV")
    
    chart_specs = [
        ('overtime', 'Relationship Between Overtime and Productivity',
         ('Weak negative correlation (r ≈ -0.12). High overtime associated with slightly lower productivity. '
         'Possible fatigue or diminishing returns. Correlation ≠ causation.'),
         prov['overtime']),
        ('incentive', 'Relationship Between Financial Incentive and Productivity',
         ('Weak positive correlation (r ≈ 0.18). Higher incentives correlate with higher productivity. '
         'May reflect performance-based pay or reverse causality.'),
         prov['incentive']),
        ('wip', 'Work in Progress vs Actual Productivity',
         ('Scatter shows wide spread. Moderate negative trend at high WIP levels. '
         'Excess WIP may indicate bottlenecks reducing throughput.'),
         prov['wip']),
        ('smv', 'Standard Minute Value vs Productivity',
         ('Complex SMV–productivity relationship. Lower SMV (simpler tasks) tend toward higher productivity. '
         'Task complexity is a key driver.'),
         prov['smv']),
    ]
    
    positions = [(0.3, 1.3), (6.7, 1.3), (0.3, 4.2), (6.7, 4.2)]
    
    for i, (key, title, expl, provenance) in enumerate(chart_specs):
        if key in charts:
            left, top = positions[i]
            add_chart_with_provenance(
                slide, charts[key], left, top, 6.2, 2.7,
                title, expl,
                f"Data: {provenance['dataset']} | Rows: {provenance['rows_used']} | "
                f"Columns: {provenance['columns_used']} | Aggregation: {provenance['aggregation']} | "
                f"Period: {provenance['date_range']} | License: {provenance['license']}"
            )
    
    add_footer(slide, 9, 18)
    slides_data.append(("Operational Factors 1", "Overtime, Incentive, WIP, SMV vs Productivity"))
    
    # ============================================================
    # SLIDE 10 - OPERATIONAL FACTOR ANALYSIS (Part 2)
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Operational Factor Analysis (Cont.)", "Team Size, Idle Time, Style Changes & Correlations")
    
    chart_specs = [
        ('workers', 'Number of Workers vs Actual Productivity',
         ('Larger teams (40–80) show wider productivity spread. '
         'Small teams (2–20) cluster at moderate levels. Coordination overhead?'),
         prov['workers']),
        ('idle_time', 'Idle Time vs Actual Productivity',
         ('High idle time (>150 min) correlates with very low productivity (<40%). '
         'Strong operational signal — idle time is a leading indicator.'),
         prov['idle_time']),
        ('style_change', 'Productivity Distribution by Number of Style Changes',
         ('0 changes: median ~78% | 1 change: ~72% | 2 changes: ~65%. '
         'Each style change reduces median productivity by ~7–13 pp.'),
         prov['style_change']),
        ('heatmap', 'Correlation Between Manufacturing Variables',
         ('Strongest: actual vs targeted (0.67), idle_time vs idle_men (0.99). '
         'Productivity negatively correlated with idle_time (-0.31) and style_changes (-0.28).'),
         prov['heatmap']),
    ]
    
    positions = [(0.3, 1.3), (6.7, 1.3), (0.3, 4.2), (6.7, 4.2)]
    
    for i, (key, title, expl, provenance) in enumerate(chart_specs):
        if key in charts:
            left, top = positions[i]
            add_chart_with_provenance(
                slide, charts[key], left, top, 6.2, 2.7,
                title, expl,
                f"Data: {provenance['dataset']} | Rows: {provenance['rows_used']} | "
                f"Columns: {provenance['columns_used']} | Aggregation: {provenance['aggregation']} | "
                f"Period: {provenance['date_range']} | License: {provenance['license']}"
            )
    
    add_footer(slide, 10, 18)
    slides_data.append(("Operational Factors 2", "Workers, Idle Time, Style Changes, Correlation Matrix"))
    
    # ============================================================
    # SLIDE 11 - MACHINE LEARNING APPROACH
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Machine Learning Approach", "Productivity Prediction — Methodology & Validation")
    
    # Pipeline diagram
    ml_steps = [
        ("Target", "actual_productivity\n(decimal proportion)"),
        ("Features", "9 numerical + 3 categorical\n(targeted, smv, wip, overtime,\nincentive, idle_time, idle_men,\nstyle_changes, workers, quarter,\ndepartment, day)"),
        ("Split", "Chronological by week\n80% earlier weeks → Training\n20% later weeks → Holdout\nNo week overlap"),
        ("CV", "GroupKFold (n=5)\nGroups = production week\nModel selection on CV R² only\nHoldout never used for selection"),
        ("Models", "DummyRegressor (baseline)\nLinear Regression\nRandom Forest (200 trees)\nGradient Boosting\nXGBoost (200 trees)"),
        ("Evaluation", "MAE, RMSE, R² on holdout\nCross-validation R² (mean ± std)\nDummy baseline comparison\nFeature importance (RF)"),
    ]
    
    for i, (title, desc) in enumerate(ml_steps):
        left = 0.3 + i * 2.15
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(1.5), Inches(2.0), Inches(4.5)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = [THEME_COLORS['navy'], THEME_COLORS['blue'], 
                                     THEME_COLORS['blue_light'], THEME_COLORS['blue'],
                                     THEME_COLORS['blue_light'], THEME_COLORS['navy']][i]
        shape.line.fill.background()
        
        add_text_box(slide, left + 0.1, 1.6, 1.8, 0.4, title, 
                     font_size=14, bold=True, color=THEME_COLORS['white'], alignment=PP_ALIGN.CENTER)
        add_text_box(slide, left + 0.1, 2.1, 1.8, 3.0, desc, 
                     font_size=10, color=THEME_COLORS['white'], alignment=PP_ALIGN.CENTER)
        
        if i < len(ml_steps) - 1:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW, Inches(left + 2.0), Inches(3.5), Inches(0.15), Inches(0.3)
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = THEME_COLORS['grey_medium']
            arrow.line.fill.background()
    
    # Key principles box
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.3), Inches(6.1), Inches(12.7), Inches(1.0)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(0xE3, 0xF2, 0xFD)
    shape.line.color.rgb = THEME_COLORS['blue']
    
    add_text_box(slide, 0.5, 6.15, 12, 0.9,
                 "Key Principles: • Chronological split prevents data leakage • GroupKFold by week respects temporal dependence • "
                 "Holdout evaluated exactly once • DummyRegressor baseline ensures model adds value • "
                 "R² is coefficient of determination, NOT classification accuracy • "
                 "Dataset: Bangladesh 2015 — not transferable to MAS Sri Lanka without validation",
                 font_size=11, color=THEME_COLORS['navy'])
    
    add_footer(slide, 11, 18)
    slides_data.append(("ML Approach", "Pipeline, validation strategy & key principles"))
    
    # ============================================================
    # SLIDE 12 - MODEL PERFORMANCE & EVALUATION
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Model Performance & Evaluation", "Random Forest Selected via CV — Holdout Evaluation")
    
    if 'model_comparison' in charts:
        chart_specs = [
            ('model_comparison', 'Model Comparison (Holdout R²)',
             ('Random Forest achieves holdout R² = 0.249. Dummy baseline: -0.063. '
             'CV R² (0.395) > Holdout R² suggests some overfitting or distribution shift.'),
             prov['model_comparison']),
            ('pred_vs_actual', 'Predicted vs Actual Productivity (Holdout)',
             ('Points near diagonal indicate good predictions. '
             'Spread increases at higher productivity — model less certain at extremes.'),
             prov['pred_vs_actual']),
            ('residuals', 'Residual Distribution (Holdout)',
             ('Residuals centred near zero with slight negative skew. '
             'MAE = 9.6 pp, RMSE = 14.2 pp. No strong heteroscedasticity.'),
             prov['residuals']),
            ('feature_importance', 'Feature Importance (Random Forest)',
             ('Top drivers: targeted_productivity, no_of_workers, over_time, smv, incentive. '
             'Department and day have lower importance. Targeted productivity is dominant signal.'),
             prov['feature_importance']),
        ]
        
        positions = [(0.3, 1.3), (6.7, 1.3), (0.3, 4.2), (6.7, 4.2)]
        
        for i, (key, title, expl, provenance) in enumerate(chart_specs):
            if key in charts:
                left, top = positions[i]
                add_chart_with_provenance(
                    slide, charts[key], left, top, 6.2, 2.7,
                    title, expl,
                    f"Data: {provenance['dataset']} | Rows: {provenance['rows_used']} | "
                    f"Columns: {provenance['columns_used']} | Aggregation: {provenance['aggregation']} | "
                    f"Period: {provenance['date_range']} | License: {provenance['license']}"
                )
    
    # Metrics summary
    add_text_box(slide, 0.3, 7.0, 12.5, 0.4,
                 "Random Forest | Holdout MAE: 9.6 pp | RMSE: 14.2 pp | R²: 0.249 | CV R²: 0.395 ± 0.090 | Dummy R²: -0.063",
                 font_size=11, bold=True, color=THEME_COLORS['navy'], alignment=PP_ALIGN.CENTER)
    
    add_footer(slide, 12, 18)
    slides_data.append(("Model Performance", "Comparison, predictions, residuals, feature importance"))
    
    # ============================================================
    # SLIDE 13 - DATA GOVERNANCE & QUALITY
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Data Governance & Quality", "Inventory, Completeness, Freshness, Lineage & Controls")
    
    gov_items = [
        ("Dataset Inventory", "6 registered datasets | 1 downloaded | 1 restricted | 3 pending | 1 unverified"),
        ("Data Quality", "Garment dataset: 1,197 records, 15 cols, 99.8% completeness, 0 duplicates, WIP 42% missing (imputed)"),
        ("Data Freshness", "UCI dataset retrieved once (no automated refresh) | Publication: 2015 | No scheduled updates"),
        ("Data Lineage", "Source CSV → Validation → Parquet → Analytics → ML → Dashboard (fully traced)"),
        ("Governance Controls", "10 controls: 5 verified, 2 not verified, 2 not applicable, 1 not assessed"),
    ]
    
    for i, (title, desc) in enumerate(gov_items):
        top = 1.5 + i * 1.1
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(top), Inches(12.3), Inches(1.0)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = THEME_COLORS['white'] if i % 2 == 0 else THEME_COLORS['grey_light']
        shape.line.color.rgb = THEME_COLORS['grey_light']
        shape.line.width = Pt(1)
        
        add_text_box(slide, 0.7, top + 0.1, 3, 0.4, title, font_size=14, bold=True, color=THEME_COLORS['navy'])
        add_text_box(slide, 3.8, top + 0.1, 8.8, 0.8, desc, font_size=12, color=THEME_COLORS['text'])
    
    # Status donut chart data
    add_text_box(slide, 0.5, 6.2, 12, 0.8,
                 "Acquisition Status: ✅ Downloaded (1) | 🔒 Restricted (1) | 🔄 Pending (3) | ❓ Unverified (1) | "
                 "License: CC BY 4.0 (1) | Public Report (1) | WB Terms (1) | ILO Terms (1) | UN Terms (1) | Research (1) | "
                 "No formal regulatory compliance certification. Governance dashboard available at /Data Governance & Quality.",
                 font_size=10, color=THEME_COLORS['text_muted'])
    
    add_footer(slide, 13, 18)
    slides_data.append(("Data Governance", "Inventory, quality, freshness, lineage, controls"))
    
    # ============================================================
    # SLIDE 14 - DATA SECURITY & PROTECTION
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Data Security & Protection Posture", "Project-Level Security Assessment — NOT MAS Corporate Security")
    
    sec_items = [
        ("Security Controls", "12 checks: 5 passed | 1 failed | 2 warning | 4 not assessed | No critical findings"),
        (".gitignore", "✅ Excludes .env, venv, __pycache__, data/raw/, models/, *.key, *.token"),
        ("Secret Scanning", "✅ 0 secrets detected in source code (regex patterns for API keys, passwords, tokens)"),
        ("Dependency Audit", "🔄 pip-audit not installed — run 'pip install pip-audit' for vulnerability scan"),
        ("Large Files", "✅ No files >50MB in repository"),
        ("Raw Data Tracking", "⚠️ Raw data files present in data/raw/ (gitignored — not committed)"),
        ("SQL Injection", "✅ No f-string SQL patterns detected"),
        ("Error Handling", "⚠️ 2 bare except Exception clauses found — review logging"),
        ("Config Defaults", "✅ No debug=True or default secrets in config"),
        ("Dataset Sensitivity", "1 High (HR), 1 High (Finance), 2 Medium, 3 Low — based on data type classification"),
    ]
    
    for i, (title, desc) in enumerate(sec_items):
        top = 1.5 + i * 0.55
        icon = "✅" if "✅" in desc else ("⚠️" if "⚠️" in desc else ("🔄" if "🔄" in desc else ""))
        add_text_box(slide, 0.5, top, 12, 0.5, f"{icon} {title}: {desc}", font_size=11, color=THEME_COLORS['text'])
    
    add_text_box(slide, 0.5, 6.5, 12, 0.8,
                 "Disclaimer: This assesses the project repository and application security only. "
                 "It does not monitor MAS Holdings internal systems, networks, or employee accounts. "
                 "Security dashboard available at /Data Security & Protection.",
                 font_size=10, color=THEME_COLORS['warning'])
    
    add_footer(slide, 14, 18)
    slides_data.append(("Data Security", "Git, secrets, dependencies, raw data, SQL, sensitivity"))
    
    # ============================================================
    # SLIDE 15 - DECISION SUPPORT & MANAGEMENT VALUE
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Decision Support & Management Value", "Automated Insights from Genuine Analytical Results")
    
    insights = [
        ("Productivity Trend", "+2.1% change (recent vs early 100 records)", 
         "Recent: 74.8% | Early: 73.3% | Source: UCI Dataset | Limitation: Single factory, Bangladesh 2015",
         "success"),
        ("Department Performance Gap", "7.1 pp between Sewing (77.2%) and Finishing (70.1%)",
         "Investigate process differences, skill levels, or equipment. Direct measurement, high confidence.",
         "warning"),
        ("Data Coverage Gap", "Only 1/6 datasets acquired",
         ("Supply Chain, HR, Finance, Sustainability, Quality dashboards show empty states. "
         "Priority: UN Comtrade, ILOSTAT, CSE financial data."),
         "danger"),
        ("Model Performance", "Random Forest R² = 0.249 on holdout (vs dummy -0.063)",
         "Selected via GroupKFold CV (R² = 0.395). Limited generalisability — Bangladesh 2015 data only.",
         "info"),
    ]
    
    for i, (title, metric, detail, type_) in enumerate(insights):
        left = 0.5 + (i % 2) * 6.3
        top = 1.5 + (i // 2) * 2.5
        
        border_color = {"success": THEME_COLORS['success'], "warning": THEME_COLORS['warning'],
                       "danger": THEME_COLORS['danger'], "info": THEME_COLORS['blue']}[type_]
        
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(6.0), Inches(2.2)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = THEME_COLORS['white']
        shape.line.color.rgb = border_color
        shape.line.width = Pt(3)
        
        add_text_box(slide, left + 0.2, top + 0.1, 5.6, 0.4, title, 
                     font_size=15, bold=True, color=THEME_COLORS['navy'])
        add_text_box(slide, left + 0.2, top + 0.5, 5.6, 0.4, metric, 
                     font_size=13, bold=True, color=border_color)
        add_text_box(slide, left + 0.2, top + 0.95, 5.6, 1.0, detail, 
                     font_size=10, color=THEME_COLORS['text_muted'])
    
    # Recommended investigations
    add_text_box(slide, 0.5, 5.5, 12, 0.4, "Prioritised Investigations", 
                 font_size=16, bold=True, color=THEME_COLORS['navy'])
    
    investigations = [
        ("High", "Acquire UN Comtrade API key for HS 61/62 apparel trade data"),
        ("High", "Download ILOSTAT Sri Lanka workforce statistics (public, no registration)"),
        ("Medium", "Extract MAS Impact Report sustainability metrics (energy, water, waste, emissions)"),
        ("Medium", "Collect public CSE financial statements for listed apparel companies"),
        ("Low", "Verify AITEX/DME fabric defect dataset access and reuse rights"),
    ]
    
    for i, (priority, action) in enumerate(investigations):
        badge_color = {"High": THEME_COLORS['danger'], "Medium": THEME_COLORS['warning'], "Low": THEME_COLORS['blue']}[priority]
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(5.9 + i * 0.32), Inches(12.3), Inches(0.28)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = THEME_COLORS['white']
        shape.line.color.rgb = badge_color
        shape.line.width = Pt(2)
        
        add_text_box(slide, 0.7, 5.9 + i * 0.32, 10, 0.25, f"[{priority}] {action}", 
                     font_size=11, color=THEME_COLORS['text'])
        add_text_box(slide, 10.5, 5.9 + i * 0.32, 2, 0.25, priority, 
                     font_size=9, bold=True, color=badge_color, alignment=PP_ALIGN.RIGHT)
    
    add_footer(slide, 15, 18)
    slides_data.append(("Decision Support", "Automated insights & prioritised investigations"))
    
    # ============================================================
    # SLIDE 16 - LIMITATIONS & FUTURE DEVELOPMENT
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Limitations & Future Development", "Transparent Assessment & Roadmap")
    
    # Limitations
    add_text_box(slide, 0.5, 1.5, 6.0, 0.4, "Current Limitations", font_size=18, bold=True, color=THEME_COLORS['danger'])
    
    limitations = [
        "🇧🇩 Geographic mismatch — Bangladesh factory data, not Sri Lanka or MAS",
        "🏭 Single-factory scope — 1,197 records from one facility in 2015",
        "📅 Limited time span — ~59 production days, no multi-year trends",
        "❌ No MAS internal data — zero proprietary operational data used",
        "📊 5 of 6 departments have no verified data — dashboards show acquisition status only",
        "🔄 No automated refresh pipeline — all datasets retrieved once",
        "⚖️ License restrictions — some datasets prohibit redistribution of raw data",
        "🎯 Model not transferable — trained on Bangladesh data, not validated for Sri Lanka",
    ]
    
    for i, lim in enumerate(limitations):
        add_text_box(slide, 0.5, 2.0 + i * 0.5, 6.0, 0.5, lim, font_size=12, color=THEME_COLORS['text'])
    
    # Future development
    add_text_box(slide, 7.0, 1.5, 6.0, 0.4, "Future Development Roadmap", font_size=18, bold=True, color=THEME_COLORS['blue'])
    
    future = [
        ("1", "Quality Analytics", "AITEX/DME fabric defect image datasets", "High effort — access verification, image processing"),
        ("2", "Supply Chain Analytics", "UN Comtrade HS 61/62, Sri Lanka EDB", "Medium — API key registration"),
        ("3", "HR Analytics", "ILOSTAT, World Bank Enterprise Survey", "Medium — registration for microdata"),
        ("4", "Finance Analytics", "CSE disclosures, public annual reports", "Medium — multi-source collection"),
        ("5", "Sustainability Analytics", "MAS Impact Reports, Sri Lanka energy stats", "Low — PDF extraction"),
        ("6", "Internal Data Collaboration", "Approved MAS operational data (if available)", "Future — requires formal agreement"),
    ]
    
    for i, (num, title, source, effort) in enumerate(future):
        top = 2.0 + i * 0.85
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(top), Inches(5.8), Inches(0.75)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = THEME_COLORS['white']
        shape.line.color.rgb = THEME_COLORS['blue_light']
        shape.line.width = Pt(1)
        
        add_text_box(slide, 7.2, top + 0.05, 0.4, 0.3, num, font_size=16, bold=True, color=THEME_COLORS['blue'])
        add_text_box(slide, 7.7, top + 0.05, 3.0, 0.3, title, font_size=13, bold=True, color=THEME_COLORS['navy'])
        add_text_box(slide, 7.7, top + 0.35, 5.0, 0.35, f"Source: {source}", font_size=10, color=THEME_COLORS['text'])
        add_text_box(slide, 7.7, top + 0.5, 5.0, 0.25, f"Effort: {effort}", font_size=9, color=THEME_COLORS['text_muted'])
    
    add_footer(slide, 16, 18)
    slides_data.append(("Limitations & Future", "Transparent limitations & 6-item roadmap"))
    
    # ============================================================
    # SLIDE 17 - CONCLUSION
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    add_slide_title(slide, "Conclusion", "What Has Been Delivered & What It Demonstrates")
    
    delivered = [
        "✅ Professional interactive dashboard (8 pages) with Streamlit + Plotly",
        "✅ Verified manufacturing dataset (UCI, 1,197 records, Bangladesh 2015)",
        "✅ 15+ manufacturing visualisations: trends, distributions, relationships, comparisons",
        "✅ Rigorous ML pipeline: chronological split, GroupKFold CV, holdout evaluation",
        "✅ 5 models evaluated: Random Forest selected (R² = 0.249 holdout)",
        "✅ Data Governance dashboard: inventory, quality, freshness, lineage, controls",
        "✅ Data Security dashboard: gitignore, secrets, dependencies, sensitivity classification",
        "✅ Decision Support Centre: automated insights with provenance & limitations",
        "✅ Dynamic navigation: only verified-data pages shown",
        "✅ Comprehensive testing: pytest + Ruff, reproducible environment",
        "✅ Public GitHub repository with full source code and documentation",
    ]
    
    for i, item in enumerate(delivered):
        add_text_box(slide, 0.5, 1.5 + i * 0.45, 12, 0.4, item, font_size=13, color=THEME_COLORS['text'])
    
    # Key demonstration
    add_text_box(slide, 0.5, 6.0, 12, 0.4, "This Project Demonstrates:", font_size=18, bold=True, color=THEME_COLORS['navy'])
    
    demos = [
        "End-to-end Data Science: ingestion → validation → ML → BI → governance → security",
        "Enterprise-grade practices: provenance tracking, data quality, CV methodology, security scanning",
        "Business communication: KPI cards, executive insights, decision support, limitation transparency",
        "Technical rigour: no synthetic data, no false attribution, chronological validation, baseline comparison",
    ]
    
    for i, demo in enumerate(demos):
        add_text_box(slide, 0.5, 6.5 + i * 0.3, 12, 0.3, f"▸ {demo}", font_size=13, color=THEME_COLORS['text'])
    
    add_footer(slide, 17, 18)
    slides_data.append(("Conclusion", "Delivered capabilities & demonstrated competencies"))
    
    # ============================================================
    # SLIDE 18 - GITHUB & PROJECT PUBLICATION
    # ============================================================
    slide = prs.slides.add_slide(blank_layout)
    
    # Background
    bg_shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5)
    )
    bg_shape.fill.solid()
    bg_shape.fill.fore_color.rgb = THEME_COLORS['navy']
    bg_shape.line.fill.background()
    
    # Accent line
    accent = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.8), Inches(2), Inches(0.06)
    )
    accent.fill.solid()
    accent.fill.fore_color.rgb = THEME_COLORS['blue']
    accent.line.fill.background()
    
    add_text_box(slide, 0.8, 1.5, 11, 1.0, "Sri Lanka Apparel Intelligence Platform", 
                 font_size=44, bold=True, color=THEME_COLORS['white'])
    
    add_text_box(slide, 0.8, 2.9, 11, 1.5, 
                 "Project source code, documentation and approved supporting materials\nhave been published on GitHub.",
                 font_size=24, color=THEME_COLORS['blue_light'])
    
    # GitHub info
    add_text_box(slide, 0.8, 4.5, 11, 1.5,
                 "Repository:\nhttps://github.com/abdhurrahmanashfar/sri-lanka-apparel-intelligence\n\nGitHub Username:\nabdhurrahmanashfar",
                 font_size=18, color=THEME_COLORS['white'])
    
    add_text_box(slide, 0.8, 6.2, 11, 0.5, 
                 "Independent portfolio project — Not commissioned or endorsed by MAS Holdings",
                 font_size=12, color=THEME_COLORS['grey_medium'])
    
    add_text_box(slide, 0.8, 6.8, 11, 0.5, "Thank You", font_size=36, bold=True, color=THEME_COLORS['blue'])
    
    slides_data.append(("GitHub & Publication", "Repository link & closing"))
    
    # Save presentation
    pptx_path = OUTPUT_DIR / "Sri_Lanka_Apparel_Intelligence_Presentation.pptx"
    prs.save(str(pptx_path))
    print(f"Presentation saved to: {pptx_path}")
    
    return pptx_path, slides_data


def generate_provenance_csv(prov, charts):
    """Generate CSV with graph provenance."""
    rows = []
    for key, path in charts.items():
        p = prov.get(key, {})
        rows.append({
            'chart_id': key,
            'chart_file': path,
            'dataset': p.get('dataset', ''),
            'publisher': p.get('publisher', ''),
            'source_url': p.get('source_url', ''),
            'raw_rows': p.get('raw_rows', ''),
            'rows_used': p.get('rows_used', ''),
            'columns_used': p.get('columns_used', ''),
            'filters': p.get('filters', ''),
            'missing_treatment': p.get('missing_treatment', ''),
            'aggregation': p.get('aggregation', ''),
            'date_range': p.get('date_range', ''),
            'metric': p.get('metric', ''),
            'license': p.get('license', ''),
        })
    
    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "graph_data_provenance.csv"
    df.to_csv(csv_path, index=False)
    print(f"Provenance CSV saved to: {csv_path}")
    return csv_path


def generate_slide_content_md(slides_data):
    """Generate markdown summary of slides."""
    md = ["# Presentation Slide Content\n"]
    for i, (title, desc) in enumerate(slides_data, 1):
        md.append(f"## Slide {i}: {title}\n{desc}\n")
    md_path = OUTPUT_DIR / "slide_content.md"
    md_path.write_text("\n".join(md))
    print(f"Slide content markdown saved to: {md_path}")
    return md_path


def generate_readme():
    """Generate README for presentation folder."""
    readme = """# Sri Lanka Apparel Intelligence Platform — Presentation

This folder contains the professional PowerPoint presentation and generation artifacts.

## Files

- `Sri_Lanka_Apparel_Intelligence_Presentation.pptx` — Main presentation (18 slides)
- `generate_presentation.py` — Reproducible generation script
- `graph_data_provenance.csv` — Data provenance for every chart
- `slide_content.md` — Slide-by-slide content summary
- `images/` — High-resolution chart PNGs (1600×900 @ 2x scale)

## Generation

```bash
cd presentation
python generate_presentation.py
```

Requires project environment with all dependencies installed.

## Data Provenance

Every chart in the presentation has traceable provenance in `graph_data_provenance.csv` including:
- Dataset name, publisher, source URL
- Raw row count and rows used by chart
- Exact columns and filters
- Aggregation method
- Measurement units and date range
- License information

## Disclaimer

This is an independent research and portfolio project. It is not commissioned, endorsed, or affiliated with MAS Holdings.
"""
    readme_path = OUTPUT_DIR / "README.md"
    readme_path.write_text(readme)
    print(f"README saved to: {readme_path}")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Sri Lanka Apparel Intelligence Platform")
    print("Presentation Generation")
    print("=" * 60)
    
    # Load data
    print("\nLoading dataset...")
    df = load_and_prepare_data()
    print(f"Loaded {len(df)} records, {df['date'].nunique()} dates, {df['department'].nunique()} departments")
    
    # Generate charts
    print("\nGenerating charts...")
    charts = generate_all_charts(df)
    print(f"Generated {len(charts)} chart images")
    
    # Build provenance
    print("\nBuilding provenance...")
    prov = build_provenance_dict(df, charts)
    
    # Create presentation
    print("\nCreating PowerPoint...")
    pptx_path, slides_data = create_presentation(charts, prov, df)
    
    # Generate artifacts
    print("\nGenerating artifacts...")
    generate_provenance_csv(prov, charts)
    generate_slide_content_md(slides_data)
    generate_readme()
    
    # Copy generation script (avoid same file error)
    import shutil
    script_src = Path(__file__).resolve()
    script_dst = OUTPUT_DIR / "generate_presentation.py"
    if script_src != script_dst:
        shutil.copy(script_src, script_dst)
        print(f"Generation script copied to: {script_dst}")
    else:
        print("Generation script already in output directory")
    
    print("\n" + "=" * 60)
    print("PRESENTATION GENERATION COMPLETE")
    print("=" * 60)
    print(f"PowerPoint: {pptx_path}")
    print(f"Slides: {len(slides_data)}")
    print(f"Charts: {len(charts)}")
    print(f"Artifacts in: {OUTPUT_DIR}")
