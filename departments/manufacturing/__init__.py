"""Manufacturing analytics and visualisations."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from app.components.charts import (
    apply_template,
    dual_axis_chart,
    feature_importance_chart,
    model_comparison_chart,
    prediction_vs_actual_chart,
    residual_histogram,
)
from app.theme import THEME
from departments.manufacturing.schema import (
    DAY_ORDER,
    DISPLAY_LABELS,
    NUMERICAL_COLUMNS,
    QUARTER_ORDER,
)


def productivity_summary(df: pd.DataFrame) -> dict:
    """Summary statistics using percentage values."""
    return {
        "records": len(df),
        "mean_actual_pct": round(float(df["actual_productivity_pct"].mean()), 2),
        "mean_targeted_pct": round(float(df["targeted_productivity_pct"].mean()), 2),
        "gap_pct": round(float(df["productivity_gap_pct"].mean()), 2),
        "std_actual_pct": round(float(df["actual_productivity_pct"].std()), 2),
    }


def by_department(df: pd.DataFrame) -> pd.DataFrame:
    """Productivity statistics by department."""
    g = df.groupby("department").agg(
        records=("actual_productivity_pct", "count"),
        mean_actual_pct=("actual_productivity_pct", "mean"),
        mean_targeted_pct=("targeted_productivity_pct", "mean"),
        mean_gap_pct=("productivity_gap_pct", "mean"),
        mean_smv=("smv", "mean"),
        mean_workers=("no_of_workers", "mean"),
    ).reset_index()
    return g.round(2)


def by_team(df: pd.DataFrame) -> pd.DataFrame:
    """Productivity statistics by team."""
    g = df.groupby("team").agg(
        records=("actual_productivity_pct", "count"),
        mean_actual_pct=("actual_productivity_pct", "mean"),
    ).reset_index().sort_values("mean_actual_pct", ascending=False)
    return g.round(2)


def correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Correlation matrix of numerical features."""
    num_df = df[NUMERICAL_COLUMNS].copy()
    # Use percentage versions for productivity
    num_df["actual_productivity_pct"] = df["actual_productivity_pct"]
    num_df["targeted_productivity_pct"] = df["targeted_productivity_pct"]
    return num_df.corr().round(3)


def productivity_trend_chart(df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Daily actual vs targeted productivity trend."""
    daily = df.groupby("date").agg(
        actual_pct=("actual_productivity_pct", "mean"),
        targeted_pct=("targeted_productivity_pct", "mean"),
    ).reset_index()
    
    fig = dual_axis_chart(
        daily, "date", "actual_pct", "targeted_pct",
        "Daily Actual vs Targeted Productivity",
        "Actual Productivity (%)", "Targeted Productivity (%)",
        height=height
    )
    # Update axis labels
    fig.update_layout(
        xaxis_title="Production Date",
        yaxis_title="Actual Productivity (%)",
        yaxis2_title="Targeted Productivity (%)",
    )
    return fig


def productivity_by_department_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Horizontal bar chart of average productivity by department."""
    dept_df = by_department(df).sort_values("mean_actual_pct", ascending=True)
    
    fig = go.Figure(go.Bar(
        x=dept_df["mean_actual_pct"],
        y=dept_df["department"],
        orientation="h",
        marker_color=THEME.blue,
        text=[f"{v:.1f}%" for v in dept_df["mean_actual_pct"]],
        textposition="outside",
        hovertemplate=(
            "Department: %{y}<br>"
            "Avg Actual Productivity: %{x:.1f}%<br>"
            "Avg Targeted Productivity: %{customdata[0]:.1f}%<br>"
            "Avg Gap: %{customdata[1]:+.1f}%<br>"
            "Records: %{customdata[2]}"
            "<extra></extra>"
        ),
        customdata=dept_df[["mean_targeted_pct", "mean_gap_pct", "records"]].values
    ))
    fig.update_layout(
        xaxis_title="Average Actual Productivity (%)",
        yaxis_title="Department",
        title="Average Productivity by Department",
        xaxis={"range": [0, max(dept_df["mean_actual_pct"].max() * 1.15, 100)]},
    )
    return apply_template(fig, height)


def productivity_by_team_chart(df: pd.DataFrame, height: int = 400, top_n: int = 15) -> go.Figure:
    """Ranked horizontal bar chart of top teams by average productivity."""
    team_df = by_team(df).head(top_n).sort_values("mean_actual_pct", ascending=True)
    
    fig = go.Figure(go.Bar(
        x=team_df["mean_actual_pct"],
        y=[f"Team {int(t)}" for t in team_df["team"]],
        orientation="h",
        marker_color=THEME.blue,
        text=[f"{v:.1f}%" for v in team_df["mean_actual_pct"]],
        textposition="outside",
        hovertemplate=(
            "Team: %{y}<br>"
            "Avg Actual Productivity: %{x:.1f}%<br>"
            "Records: %{customdata}"
            "<extra></extra>"
        ),
        customdata=team_df["records"].values
    ))
    fig.update_layout(
        xaxis_title="Average Actual Productivity (%)",
        yaxis_title="Production Team",
        title=f"Top {top_n} Production Teams by Average Productivity",
        xaxis={"range": [0, max(team_df["mean_actual_pct"].max() * 1.15, 100)]},
    )
    return apply_template(fig, height)


def productivity_distribution_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Histogram of actual productivity distribution."""
    fig = go.Figure(go.Histogram(
        x=df["actual_productivity_pct"],
        nbinsx=30,
        marker_color=THEME.blue,
        opacity=0.85,
        name="Actual Productivity",
        hovertemplate="Productivity: %{x:.1f}%<br>Count: %{y}<extra></extra>"
    ))
    # Add mean line
    mean_val = df["actual_productivity_pct"].mean()
    fig.add_vline(x=mean_val, line_dash="dash", line_color=THEME.danger,
                  annotation_text=f"Mean: {mean_val:.1f}%", annotation_position="top")
    fig.update_layout(
        xaxis_title="Actual Productivity (%)",
        yaxis_title="Number of Observations",
        title="Distribution of Actual Productivity",
        bargap=0.05,
    )
    return apply_template(fig, height)


def productivity_box_plot(df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Box plot of productivity by department."""
    fig = go.Figure()
    for dept in sorted(df["department"].unique()):
        dept_data = df[df["department"] == dept]["actual_productivity_pct"]
        fig.add_trace(go.Box(
            y=dept_data,
            name=dept,
            boxpoints="outliers",
            marker_color=THEME.chart_palette[len(fig.data) % len(THEME.chart_palette)],
        ))
    fig.update_layout(
        xaxis_title="Department",
        yaxis_title="Actual Productivity (%)",
        title="Productivity Variation by Department",
    )
    return apply_template(fig, height)


def overtime_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of overtime vs productivity."""
    fig = px.scatter(
        df, x="over_time", y="actual_productivity_pct",
        color="department", trendline="ols",
        opacity=0.7,
        labels={
            "over_time": "Overtime (minutes)",
            "actual_productivity_pct": "Actual Productivity (%)",
            "department": "Department"
        },
        title="Relationship Between Overtime and Productivity",
        hover_data=["date", "team", "targeted_productivity_pct"]
    )
    fig.update_traces(hovertemplate=(
        "Date: %{customdata[0]}<br>"
        "Team: %{customdata[1]}<br>"
        "Overtime: %{x} min<br>"
        "Actual Productivity: %{y:.1f}%<br>"
        "Targeted Productivity: %{customdata[2]:.1f}%<br>"
        "Department: %{fullData.name}"
        "<extra></extra>"
    ))
    return apply_template(fig, height)


def incentive_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of financial incentive vs productivity."""
    fig = px.scatter(
        df, x="incentive", y="actual_productivity_pct",
        color="department", trendline="ols",
        opacity=0.7,
        labels={
            "incentive": "Financial Incentive (BDT)",
            "actual_productivity_pct": "Actual Productivity (%)",
            "department": "Department"
        },
        title="Relationship Between Financial Incentive and Productivity",
        hover_data=["date", "team", "targeted_productivity_pct"]
    )
    fig.update_traces(hovertemplate=(
        "Date: %{customdata[0]}<br>"
        "Team: %{customdata[1]}<br>"
        "Incentive: %{x} BDT<br>"
        "Actual Productivity: %{y:.1f}%<br>"
        "Targeted Productivity: %{customdata[2]:.1f}%<br>"
        "Department: %{fullData.name}"
        "<extra></extra>"
    ))
    return apply_template(fig, height)


def wip_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of WIP vs productivity."""
    fig = px.scatter(
        df, x="wip", y="actual_productivity_pct",
        color="department", trendline="ols",
        opacity=0.7,
        labels={
            "wip": "Work in Progress (WIP)",
            "actual_productivity_pct": "Actual Productivity (%)",
            "department": "Department"
        },
        title="Work in Progress vs Actual Productivity",
        hover_data=["date", "team", "targeted_productivity_pct"]
    )
    fig.update_traces(hovertemplate=(
        "Date: %{customdata[0]}<br>"
        "Team: %{customdata[1]}<br>"
        "WIP: %{x:.0f}<br>"
        "Actual Productivity: %{y:.1f}%<br>"
        "Targeted Productivity: %{customdata[2]:.1f}%<br>"
        "Department: %{fullData.name}"
        "<extra></extra>"
    ))
    return apply_template(fig, height)


def smv_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of SMV vs productivity."""
    fig = px.scatter(
        df, x="smv", y="actual_productivity_pct",
        color="department", trendline="ols",
        opacity=0.7,
        labels={
            "smv": "Standard Minute Value (SMV)",
            "actual_productivity_pct": "Actual Productivity (%)",
            "department": "Department"
        },
        title="Standard Minute Value vs Productivity",
        hover_data=["date", "team", "targeted_productivity_pct"]
    )
    fig.update_traces(hovertemplate=(
        "Date: %{customdata[0]}<br>"
        "Team: %{customdata[1]}<br>"
        "SMV: %{x:.2f} min<br>"
        "Actual Productivity: %{y:.1f}%<br>"
        "Targeted Productivity: %{customdata[2]:.1f}%<br>"
        "Department: %{fullData.name}"
        "<extra></extra>"
    ))
    return apply_template(fig, height)


def workers_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of number of workers vs productivity."""
    fig = px.scatter(
        df, x="no_of_workers", y="actual_productivity_pct",
        color="department", trendline="ols",
        opacity=0.7,
        labels={
            "no_of_workers": "Number of Workers",
            "actual_productivity_pct": "Actual Productivity (%)",
            "department": "Department"
        },
        title="Number of Workers vs Actual Productivity",
        hover_data=["date", "team", "targeted_productivity_pct"]
    )
    fig.update_traces(hovertemplate=(
        "Date: %{customdata[0]}<br>"
        "Team: %{customdata[1]}<br>"
        "Workers: %{x:.1f}<br>"
        "Actual Productivity: %{y:.1f}%<br>"
        "Targeted Productivity: %{customdata[2]:.1f}%<br>"
        "Department: %{fullData.name}"
        "<extra></extra>"
    ))
    return apply_template(fig, height)


def idle_time_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of idle time vs productivity."""
    fig = px.scatter(
        df, x="idle_time", y="actual_productivity_pct",
        color="department", trendline="ols",
        opacity=0.7,
        labels={
            "idle_time": "Idle Time (minutes)",
            "actual_productivity_pct": "Actual Productivity (%)",
            "department": "Department"
        },
        title="Idle Time vs Actual Productivity",
        hover_data=["date", "team", "targeted_productivity_pct", "idle_men"]
    )
    fig.update_traces(hovertemplate=(
        "Date: %{customdata[0]}<br>"
        "Team: %{customdata[1]}<br>"
        "Idle Time: %{x} min<br>"
        "Actual Productivity: %{y:.1f}%<br>"
        "Targeted Productivity: %{customdata[2]:.1f}%<br>"
        "Idle Workers: %{customdata[3]}<br>"
        "Department: %{fullData.name}"
        "<extra></extra>"
    ))
    return apply_template(fig, height)


def correlation_heatmap_chart(df: pd.DataFrame, height: int = 450) -> go.Figure:
    """Correlation heatmap of manufacturing variables."""
    # Select numerical columns for correlation
    corr_cols = ["actual_productivity_pct", "targeted_productivity_pct", "smv", "wip", 
                 "over_time", "incentive", "idle_time", "idle_men", 
                 "no_of_style_change", "no_of_workers"]
    corr_df = df[corr_cols].corr().round(2)
    
    # Use display names for axes
    display_cols = [DISPLAY_LABELS.get(c, c) for c in corr_cols]
    corr_df.index = display_cols
    corr_df.columns = display_cols
    
    fig = go.Figure(data=go.Heatmap(
        z=corr_df.values,
        x=corr_df.columns,
        y=corr_df.index,
        colorscale="RdBu",
        zmin=-1,
        zmax=1,
        text=np.round(corr_df.values, 2),
        texttemplate="%{text}",
        textfont={"size": 10},
        colorbar={"title": "Correlation", "thickness": 15},
    ))
    fig.update_layout(
        title="Correlation Between Manufacturing Variables",
        xaxis_side="bottom",
        height=height,
    )
    return apply_template(fig, height)


def style_change_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Box plot of productivity by number of style changes."""
    fig = go.Figure()
    for n_changes in sorted(df["no_of_style_change"].unique()):
        data = df[df["no_of_style_change"] == n_changes]["actual_productivity_pct"]
        fig.add_trace(go.Box(
            y=data,
            name=f"{int(n_changes)} Change{'s' if n_changes != 1 else ''}",
            boxpoints="outliers",
            marker_color=THEME.chart_palette[len(fig.data) % len(THEME.chart_palette)],
        ))
    fig.update_layout(
        xaxis_title="Number of Style Changes",
        yaxis_title="Actual Productivity (%)",
        title="Productivity Distribution by Number of Style Changes",
    )
    return apply_template(fig, height)


def quarterly_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Quarterly productivity comparison."""
    quarterly = df.groupby("quarter").agg(
        actual_pct=("actual_productivity_pct", "mean"),
        targeted_pct=("targeted_productivity_pct", "mean"),
    ).reset_index()
    # Order quarters
    quarterly["quarter"] = pd.Categorical(quarterly["quarter"], categories=QUARTER_ORDER, ordered=True)
    quarterly = quarterly.sort_values("quarter")
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=quarterly["quarter"], y=quarterly["actual_pct"],
        name="Actual Productivity", marker_color=THEME.blue,
        text=[f"{v:.1f}%" for v in quarterly["actual_pct"]], textposition="outside"
    ))
    fig.add_trace(go.Bar(
        x=quarterly["quarter"], y=quarterly["targeted_pct"],
        name="Targeted Productivity", marker_color=THEME.blue_light,
        text=[f"{v:.1f}%" for v in quarterly["targeted_pct"]], textposition="outside"
    ))
    fig.update_layout(
        barmode="group",
        xaxis_title="Production Period",
        yaxis_title="Productivity (%)",
        title="Quarterly Productivity: Actual vs Targeted",
    )
    return apply_template(fig, height)


def day_of_week_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Average productivity by day of week."""
    daily = df.groupby("day")["actual_productivity_pct"].mean().reset_index()
    daily["day"] = pd.Categorical(daily["day"], categories=DAY_ORDER, ordered=True)
    daily = daily.sort_values("day").dropna()
    
    fig = go.Figure(go.Bar(
        x=daily["day"], y=daily["actual_productivity_pct"],
        marker_color=THEME.blue,
        text=[f"{v:.1f}%" for v in daily["actual_productivity_pct"]], textposition="outside",
        hovertemplate="Day: %{x}<br>Avg Productivity: %{y:.1f}%<extra></extra>"
    ))
    fig.update_layout(
        xaxis_title="Day of Week",
        yaxis_title="Average Actual Productivity (%)",
        title="Average Productivity by Day of Week",
    )
    return apply_template(fig, height)


def feature_importance_chart_manufacturing(model, feature_names: list[str], height: int = 400) -> go.Figure:
    """Feature importance from trained model."""
    if hasattr(model, "named_steps"):
        model_step = model.named_steps.get("model")
        preprocessor = model.named_steps.get("pre")
        if hasattr(model_step, "feature_importances_") and preprocessor is not None:
            importances = model_step.feature_importances_
            # Get feature names from preprocessor (after OneHotEncoding)
            try:
                cat_encoder = preprocessor.named_transformers_["cat"]
                cat_features = cat_encoder.get_feature_names_out(["department", "quarter", "day"])
                all_features = list(feature_names[:9]) + list(cat_features)  # 9 numerical + encoded categorical
            except (AttributeError, KeyError):
                all_features = feature_names
            
            # Map feature names to display names
            display_names = [DISPLAY_LABELS.get(f, f.replace("_", " ").title()) for f in all_features]
            
            # Ensure lengths match
            if len(display_names) == len(importances):
                return feature_importance_chart(display_names, importances, "Feature Importance (Random Forest)", height=height)
            else:
                # Fallback: use generic names
                display_names = [f"Feature {i}" for i in range(len(importances))]
                return feature_importance_chart(display_names, importances, "Feature Importance (Random Forest)", height=height)
    return go.Figure()


def prediction_vs_actual_chart_manufacturing(y_true: np.ndarray, y_pred: np.ndarray, height: int = 350) -> go.Figure:
    """Prediction vs actual scatter (percentage values)."""
    y_true_pct = y_true * 100
    y_pred_pct = y_pred * 100
    fig = prediction_vs_actual_chart(y_true_pct, y_pred_pct, "Predicted vs Actual Productivity", height=height)
    fig.update_layout(
        xaxis_title="Actual Productivity (%)",
        yaxis_title="Predicted Productivity (%)",
    )
    return fig


def residual_chart_manufacturing(y_true: np.ndarray, y_pred: np.ndarray, height: int = 350) -> go.Figure:
    """Residual histogram (percentage values)."""
    residuals_pct = (y_true - y_pred) * 100
    fig = residual_histogram(residuals_pct, "Residual Distribution", height=height)
    fig.update_layout(
        xaxis_title="Residual (%)",
        yaxis_title="Frequency",
    )
    return fig


def model_comparison_chart_manufacturing(results: dict, height: int = 350) -> go.Figure:
    """Model comparison chart using holdout R²."""
    return model_comparison_chart(results, "holdout_r2", "Model Comparison (Holdout R²)", height=height)
