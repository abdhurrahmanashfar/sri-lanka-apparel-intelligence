"""Manufacturing analytics and visualisations."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from app.components.charts import (
    apply_template,
    bar_chart,
    box_plot,
    dual_axis_chart,
    feature_importance_chart,
    heatmap_chart,
    histogram_chart,
    horizontal_bar_chart,
    kpi_trend_chart,
    model_comparison_chart,
    prediction_vs_actual_chart,
    residual_histogram,
    scatter_chart,
)
from app.theme import THEME

__all__ = [
    "THEME",
    "apply_template",
    "bar_chart",
    "box_plot",
    "by_department",
    "by_team",
    "correlation_heatmap_chart",
    "correlation_matrix",
    "day_of_week_chart",
    "dual_axis_chart",
    "feature_importance_chart",
    "feature_importance_chart_manufacturing",
    "heatmap_chart",
    "histogram_chart",
    "horizontal_bar_chart",
    "idle_time_chart",
    "incentive_vs_productivity_chart",
    "kpi_trend_chart",
    "model_comparison_chart",
    "model_comparison_chart_manufacturing",
    "overtime_vs_productivity_chart",
    "prediction_vs_actual_chart",
    "prediction_vs_actual_chart_manufacturing",
    "productivity_box_plot",
    "productivity_by_department_chart",
    "productivity_by_team_chart",
    "productivity_distribution_chart",
    "productivity_summary",
    "productivity_trend_chart",
    "quarterly_productivity_chart",
    "residual_chart_manufacturing",
    "residual_histogram",
    "scatter_chart",
    "smv_vs_productivity_chart",
    "style_change_chart",
    "wip_vs_productivity_chart",
    "workers_vs_productivity_chart",
]


def productivity_summary(df: pd.DataFrame) -> dict:
    return {
        "records": len(df),
        "mean_actual": round(float(df["actual_productivity"].mean()), 4),
        "mean_targeted": round(float(df["targeted_productivity"].mean()), 4),
        "gap": round(float((df["actual_productivity"] - df["targeted_productivity"]).mean()), 4),
        "std_actual": round(float(df["actual_productivity"].std()), 4),
    }


def by_department(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("department").agg(
        records=("actual_productivity", "count"),
        mean_actual=("actual_productivity", "mean"),
        mean_targeted=("targeted_productivity", "mean"),
        mean_smv=("smv", "mean"),
        mean_workers=("no_of_workers", "mean"),
    ).reset_index()
    return g.round(4)


def by_team(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("team").agg(
        records=("actual_productivity", "count"),
        mean_actual=("actual_productivity", "mean"),
    ).reset_index().sort_values("mean_actual", ascending=False)
    return g.round(4)


def correlation_matrix(df: pd.DataFrame):
    num = df.select_dtypes(include=[np.number])
    return num.corr().round(3)


def productivity_trend_chart(df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Productivity trend over time with actual vs target."""
    daily = df.groupby("date").agg(
        actual=("actual_productivity", "mean"),
        targeted=("targeted_productivity", "mean"),
    ).reset_index()
    return dual_axis_chart(
        daily, "date", "actual", "targeted",
        "Daily Productivity: Actual vs Targeted",
        "Actual Productivity", "Targeted Productivity",
        height=height
    )


def productivity_by_department_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Horizontal bar chart of productivity by department."""
    dept_df = by_department(df).sort_values("mean_actual", ascending=True)
    return horizontal_bar_chart(
        dept_df, "mean_actual", "department",
        "Mean Productivity by Department",
        height=height
    )


def productivity_by_team_chart(df: pd.DataFrame, height: int = 400, top_n: int = 15) -> go.Figure:
    """Ranked horizontal bar chart of productivity by team."""
    team_df = by_team(df).head(top_n).sort_values("mean_actual", ascending=True)
    return horizontal_bar_chart(
        team_df, "mean_actual", "team",
        f"Top {top_n} Teams by Mean Productivity",
        height=height
    )


def productivity_distribution_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Histogram of actual productivity distribution."""
    return histogram_chart(
        df, "actual_productivity",
        "Actual Productivity Distribution",
        nbins=30, height=height
    )


def productivity_box_plot(df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Box plot of productivity by department."""
    return box_plot(
        df, "department", "actual_productivity",
        "Productivity Distribution by Department",
        height=height
    )


def overtime_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of overtime vs productivity."""
    return scatter_chart(
        df, "over_time", "actual_productivity",
        "Overtime vs Productivity",
        color="department", trendline="ols",
        height=height
    )


def incentive_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of incentive vs productivity."""
    return scatter_chart(
        df, "incentive", "actual_productivity",
        "Incentive vs Productivity",
        color="department", trendline="ols",
        height=height
    )


def wip_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Scatter plot of WIP vs productivity."""
    return scatter_chart(
        df, "wip", "actual_productivity",
        "Work in Progress vs Productivity",
        color="department", trendline="ols",
        height=height
    )


def correlation_heatmap_chart(df: pd.DataFrame, height: int = 450) -> go.Figure:
    """Correlation heatmap of numerical features."""
    num = df.select_dtypes(include=[np.number])
    corr = num.corr().round(2)
    return heatmap_chart(corr, "Feature Correlation Matrix", height=height)


def feature_importance_chart_manufacturing(model, feature_names: list[str], height: int = 400) -> go.Figure:
    """Feature importance from trained model."""
    if hasattr(model, "named_steps"):
        model_step = model.named_steps.get("model")
        if hasattr(model_step, "feature_importances_"):
            importances = model_step.feature_importances_
            return feature_importance_chart(feature_names, importances, "Feature Importance (Random Forest)", height=height)
    return go.Figure()


def prediction_vs_actual_chart_manufacturing(y_true: np.ndarray, y_pred: np.ndarray, height: int = 350) -> go.Figure:
    """Prediction vs actual scatter."""
    return prediction_vs_actual_chart(y_true, y_pred, "Predicted vs Actual Productivity", height=height)


def residual_chart_manufacturing(y_true: np.ndarray, y_pred: np.ndarray, height: int = 350) -> go.Figure:
    """Residual histogram."""
    residuals = y_true - y_pred
    return residual_histogram(residuals, "Residual Distribution", height=height)


def model_comparison_chart_manufacturing(results: dict, height: int = 350) -> go.Figure:
    """Model comparison chart."""
    return model_comparison_chart(results, "holdout_r2", "Model Comparison (Holdout R²)", height=height)


def smv_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """SMV vs Productivity scatter."""
    return scatter_chart(
        df, "smv", "actual_productivity",
        "Standard Minute Value (SMV) vs Productivity",
        color="department", trendline="ols",
        height=height
    )


def workers_vs_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Number of workers vs productivity."""
    return scatter_chart(
        df, "no_of_workers", "actual_productivity",
        "Team Size vs Productivity",
        color="department", trendline="ols",
        height=height
    )


def idle_time_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Idle time vs productivity."""
    return scatter_chart(
        df, "idle_time", "actual_productivity",
        "Idle Time vs Productivity",
        color="department", trendline="ols",
        height=height
    )


def style_change_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Style change impact on productivity."""
    return box_plot(
        df, "no_of_style_change", "actual_productivity",
        "Productivity by Number of Style Changes",
        height=height
    )


def quarterly_productivity_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Quarterly productivity comparison."""
    quarterly = df.groupby("quarter").agg(
        actual=("actual_productivity", "mean"),
        targeted=("targeted_productivity", "mean"),
    ).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=quarterly["quarter"], y=quarterly["actual"], name="Actual", marker_color=THEME.blue))
    fig.add_trace(go.Bar(x=quarterly["quarter"], y=quarterly["targeted"], name="Targeted", marker_color=THEME.blue_light))
    fig.update_layout(barmode="group", title="Quarterly Productivity: Actual vs Targeted")
    return apply_template(fig, height)


def day_of_week_chart(df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Productivity by day of week."""
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    daily = df.groupby("day")["actual_productivity"].mean().reindex(day_order).reset_index()
    daily = daily.dropna()
    fig = px.bar(daily, x="day", y="actual_productivity", title="Productivity by Day of Week")
    fig.update_layout(xaxis_title="Day", yaxis_title="Mean Productivity")
    return apply_template(fig, height)

