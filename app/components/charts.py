"""Reusable Plotly chart components for enterprise dashboards."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from app.theme import PLOTLY_TEMPLATE, THEME


def apply_template(fig: go.Figure, height: int = 400) -> go.Figure:
    """Apply the enterprise theme to a Plotly figure."""
    fig.update_layout(template=PLOTLY_TEMPLATE, height=height)
    return fig


def kpi_trend_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: str | None = None,
    line_group: str | None = None,
    markers: bool = True,
    height: int = 350,
) -> go.Figure:
    """Line chart for time-series KPI trends."""
    if color:
        fig = px.line(df, x=x, y=y, color=color, line_group=line_group, markers=markers)
    else:
        fig = px.line(df, x=x, y=y, markers=markers)
        fig.update_traces(line={"color": THEME.blue, "width": 2.5}, marker={"size": 6, "color": THEME.blue})
    
    fig.update_layout(
        xaxis_title=x.replace("_", " ").title(),
        yaxis_title=y.replace("_", " ").title(),
        title=title,
        hovermode="x unified",
    )
    return apply_template(fig, height)


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: str | None = None,
    orientation: str = "v",
    text_auto: bool = True,
    height: int = 400,
    barmode: str = "group",
) -> go.Figure:
    """Bar chart for category comparisons."""
    if orientation == "h":
        fig = px.bar(df, x=x, y=y, color=color, orientation="h", text_auto=text_auto, barmode=barmode)
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    else:
        fig = px.bar(df, x=x, y=y, color=color, text_auto=text_auto, barmode=barmode)
    
    fig.update_layout(
        xaxis_title=x.replace("_", " ").title() if orientation == "v" else y.replace("_", " ").title(),
        yaxis_title=y.replace("_", " ").title() if orientation == "v" else x.replace("_", " ").title(),
        title=title,
    )
    return apply_template(fig, height)


def horizontal_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: str | None = None,
    height: int = 400,
    top_n: int | None = None,
) -> go.Figure:
    """Horizontal bar chart, optionally limited to top N."""
    plot_df = df.copy()
    if top_n and len(plot_df) > top_n:
        plot_df = plot_df.nlargest(top_n, x)
    fig = px.bar(plot_df, x=x, y=y, color=color, orientation="h", text_auto=True)
    fig.update_layout(
        yaxis={"categoryorder": "total ascending"},
        xaxis_title=x.replace("_", " ").title(),
        yaxis_title=y.replace("_", " ").title(),
        title=title,
    )
    return apply_template(fig, height)


def grouped_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str,
    title: str,
    barmode: str = "group",
    height: int = 400,
) -> go.Figure:
    """Grouped bar chart for comparing categories across groups."""
    fig = px.bar(df, x=x, y=y, color=color, barmode=barmode, text_auto=True)
    fig.update_layout(
        xaxis_title=x.replace("_", " ").title(),
        yaxis_title=y.replace("_", " ").title(),
        title=title,
        legend_title=color.replace("_", " ").title(),
    )
    return apply_template(fig, height)


def donut_chart(
    df: pd.DataFrame,
    values: str,
    names: str,
    title: str,
    hole: float = 0.55,
    height: int = 350,
    max_categories: int = 8,
) -> go.Figure:
    """Donut chart for composition."""
    plot_df = df.copy()
    if len(plot_df) > max_categories:
        top = plot_df.nlargest(max_categories - 1, values)
        other_val = plot_df[~plot_df.index.isin(top.index)][values].sum()
        other_row = pd.DataFrame({names: ["Other"], values: [other_val]})
        plot_df = pd.concat([top, other_row], ignore_index=True)
    
    fig = px.pie(plot_df, values=values, names=names, hole=hole)
    fig.update_traces(textposition="inside", textinfo="percent+label", textfont_size=11)
    fig.update_layout(title=title, showlegend=True, legend={"orientation": "v", "x": 1.02, "y": 0.5})
    return apply_template(fig, height)


def histogram_chart(
    df: pd.DataFrame,
    x: str,
    title: str,
    nbins: int = 30,
    color: str | None = None,
    height: int = 350,
    marginal: str = "box",
) -> go.Figure:
    """Histogram for distribution analysis."""
    fig = px.histogram(df, x=x, color=color, nbins=nbins, marginal=marginal, opacity=0.85)
    fig.update_layout(
        xaxis_title=x.replace("_", " ").title(),
        yaxis_title="Frequency",
        title=title,
        bargap=0.05,
    )
    return apply_template(fig, height)


def box_plot(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: str | None = None,
    height: int = 400,
) -> go.Figure:
    """Box plot for distribution comparison."""
    fig = px.box(df, x=x, y=y, color=color, points="outliers")
    fig.update_layout(
        xaxis_title=x.replace("_", " ").title(),
        yaxis_title=y.replace("_", " ").title(),
        title=title,
    )
    return apply_template(fig, height)


def scatter_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: str | None = None,
    size: str | None = None,
    trendline: str | None = None,
    height: int = 400,
    hover_data: list[str] | None = None,
) -> go.Figure:
    """Scatter plot for relationship analysis."""
    fig = px.scatter(df, x=x, y=y, color=color, size=size, trendline=trendline, hover_data=hover_data, opacity=0.7)
    fig.update_layout(
        xaxis_title=x.replace("_", " ").title(),
        yaxis_title=y.replace("_", " ").title(),
        title=title,
    )
    return apply_template(fig, height)


def heatmap_chart(
    df: pd.DataFrame,
    title: str,
    height: int = 450,
    colorscale: str = "RdBu",
    zmin: float = -1,
    zmax: float = 1,
) -> go.Figure:
    """Correlation heatmap."""
    fig = go.Figure(data=go.Heatmap(
        z=df.values,
        x=df.columns,
        y=df.index,
        colorscale=colorscale,
        zmin=zmin,
        zmax=zmax,
        text=np.round(df.values, 2),
        texttemplate="%{text}",
        textfont={"size": 10},
        colorbar={"title": "Correlation", "thickness": 15},
    ))
    fig.update_layout(title=title, xaxis_side="bottom")
    return apply_template(fig, height)


def dual_axis_chart(
    df: pd.DataFrame,
    x: str,
    y1: str,
    y2: str,
    title: str,
    y1_name: str | None = None,
    y2_name: str | None = None,
    height: int = 400,
) -> go.Figure:
    """Dual-axis line chart for comparing metrics with different scales."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y1], name=y1_name or y1,
        line={"color": THEME.blue, "width": 2.5}, mode="lines+markers"
    ))
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y2], name=y2_name or y2,
        line={"color": THEME.warning, "width": 2.5, "dash": "dot"}, mode="lines+markers",
        yaxis="y2"
    ))
    fig.update_layout(
        title=title,
        xaxis_title=x.replace("_", " ").title(),
        yaxis={"title": y1_name or y1, "side": "left"},
        yaxis2={"title": y2_name or y2, "side": "right", "overlaying": "y", "showgrid": False},
        hovermode="x unified",
    )
    return apply_template(fig, height)


def model_comparison_chart(
    results: dict[str, dict],
    metric: str = "holdout_r2",
    title: str = "Model Comparison",
    height: int = 350,
) -> go.Figure:
    """Horizontal bar chart comparing model performance."""
    models = []
    values = []
    for name, res in results.items():
        if metric in res:
            models.append(name.replace("_", " ").title())
            values.append(res[metric])
    
    df = pd.DataFrame({"model": models, metric: values}).sort_values(metric, ascending=True)
    
    colors = [THEME.success if v > 0 else THEME.danger for v in df[metric]]
    
    fig = go.Figure(go.Bar(
        x=df[metric], y=df.model, orientation="h",
        marker_color=colors, text=[f"{v:.3f}" for v in df[metric]], textposition="outside"
    ))
    fig.update_layout(
        xaxis_title=metric.upper().replace("_", " "),
        yaxis_title="Model",
        title=title,
        xaxis={"range": [min(0, min(values)*1.1), max(values)*1.2] if values else [0, 1]},
    )
    return apply_template(fig, height)


def prediction_vs_actual_chart(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    title: str = "Predicted vs Actual",
    height: int = 350,
) -> go.Figure:
    """Scatter plot of predictions vs actuals with identity line."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=y_true, y=y_pred, mode="markers",
        marker={"color": THEME.blue, "size": 8, "opacity": 0.6},
        name="Predictions"
    ))
    min_val = min(y_true.min(), y_pred.min())
    max_val = max(y_true.max(), y_pred.max())
    fig.add_trace(go.Scatter(
        x=[min_val, max_val], y=[min_val, max_val],
        mode="lines", line={"color": THEME.grey_500, "width": 2, "dash": "dash"},
        name="Perfect Prediction", showlegend=False
    ))
    fig.update_layout(
        xaxis_title="Actual",
        yaxis_title="Predicted",
        title=title,
    )
    return apply_template(fig, height)


def residual_histogram(
    residuals: np.ndarray,
    title: str = "Residual Distribution",
    height: int = 350,
) -> go.Figure:
    """Histogram of model residuals."""
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=residuals, nbinsx=30,
        marker_color=THEME.blue, opacity=0.75,
        name="Residuals"
    ))
    fig.add_trace(go.Scatter(
        x=[0, 0], y=[0, 1], mode="lines",
        line={"color": THEME.danger, "width": 2, "dash": "dash"},
        name="Zero", showlegend=False, yaxis="y2"
    ))
    fig.update_layout(
        xaxis_title="Residual",
        yaxis_title="Frequency",
        title=title,
        bargap=0.05,
    )
    return apply_template(fig, height)


def feature_importance_chart(
    features: list[str],
    importances: list[float],
    title: str = "Feature Importance",
    height: int = 400,
    top_n: int = 15,
) -> go.Figure:
    """Horizontal bar chart for feature importance."""
    df = pd.DataFrame({"feature": features, "importance": importances})
    df = df.nlargest(top_n, "importance").sort_values("importance", ascending=True)
    
    fig = go.Figure(go.Bar(
        x=df["importance"], y=df["feature"], orientation="h",
        marker_color=THEME.blue, text=[f"{v:.3f}" for v in df["importance"]], textposition="outside"
    ))
    fig.update_layout(
        xaxis_title="Importance",
        yaxis_title="Feature",
        title=title,
    )
    return apply_template(fig, height)


def status_donut_chart(
    counts: dict[str, int],
    title: str,
    color_map: dict[str, str] | None = None,
    height: int = 300,
) -> go.Figure:
    """Donut chart for status distribution."""
    default_colors = {
        "downloaded": THEME.success,
        "verified_downloaded": THEME.success,
        "verified_access_restricted": THEME.warning,
        "verified_listed_download_unconfirmed": THEME.info,
        "not_verified": THEME.grey_500,
        "not_used": THEME.grey_400,
        "passed": THEME.success,
        "failed": THEME.danger,
        "not_assessed": THEME.grey_500,
        "verified": THEME.success,
        "not verified": THEME.grey_500,
        "not applicable": THEME.grey_400,
    }
    colors = color_map or default_colors
    
    labels = list(counts.keys())
    values = list(counts.values())
    marker_colors = [colors.get(l.lower().replace(" ", "_"), THEME.grey_500) for l in labels]
    
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.55,
        marker={"colors": marker_colors, "line": {"color": THEME.white, "width": 2}},
        textposition="inside", textinfo="percent+label", textfont_size=11,
    ))
    fig.update_layout(title=title, showlegend=True, legend={"orientation": "v", "x": 1.02, "y": 0.5})
    return apply_template(fig, height)


def waterfall_chart(
    categories: list[str],
    values: list[float],
    title: str = "Waterfall Chart",
    height: int = 350,
) -> go.Figure:
    """Waterfall chart for financial changes."""
    measure = ["relative"] * len(values)
    measure[0] = "absolute"
    measure[-1] = "total"
    
    fig = go.Figure(go.Waterfall(
        name="Change", orientation="v",
        measure=measure, x=categories, y=values,
        connector={"line": {"color": THEME.grey_400}},
        increasing={"marker": {"color": THEME.success}},
        decreasing={"marker": {"color": THEME.danger}},
        totals={"marker": {"color": THEME.blue}},
    ))
    fig.update_layout(title=title, yaxis_title="Value")
    return apply_template(fig, height)

