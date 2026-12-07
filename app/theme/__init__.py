"""Enterprise dashboard theme and design system."""
from dataclasses import dataclass


@dataclass
class Theme:
    # Primary colours
    navy: str = "#0B1D3A"
    navy_light: str = "#142D5E"
    blue: str = "#1E88E5"
    blue_light: str = "#64B5F6"
    blue_pale: str = "#E3F2FD"
    
    # Neutrals
    white: str = "#FFFFFF"
    grey_50: str = "#FAFAFA"
    grey_100: str = "#F5F5F5"
    grey_200: str = "#EEEEEE"
    grey_300: str = "#E0E0E0"
    grey_400: str = "#BDBDBD"
    grey_500: str = "#9E9E9E"
    grey_600: str = "#757575"
    grey_700: str = "#616161"
    grey_800: str = "#424242"
    grey_900: str = "#212121"
    
    # Semantic colours
    success: str = "#2E7D32"
    success_light: str = "#E8F5E9"
    warning: str = "#F57F17"
    warning_light: str = "#FFF8E1"
    danger: str = "#C62828"
    danger_light: str = "#FFEBEE"
    info: str = "#0277BD"
    info_light: str = "#E1F5FE"
    
    # Chart palette (colour-blind safe)
    chart_palette: list[str] = None
    chart_palette_qual: list[str] = None
    
    # Typography
    font_family: str = "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif"
    font_size_base: str = "14px"
    font_size_sm: str = "12px"
    font_size_lg: str = "16px"
    font_size_xl: str = "20px"
    font_size_xxl: str = "28px"
    
    # Spacing
    spacing_xs: str = "4px"
    spacing_sm: str = "8px"
    spacing_md: str = "16px"
    spacing_lg: str = "24px"
    spacing_xl: str = "32px"
    
    # Border radius
    radius_sm: str = "4px"
    radius_md: str = "8px"
    radius_lg: str = "12px"
    
    # Shadows
    shadow_sm: str = "0 1px 2px rgba(0,0,0,0.05)"
    shadow_md: str = "0 4px 6px rgba(0,0,0,0.07)"
    shadow_lg: str = "0 10px 15px rgba(0,0,0,0.1)"
    
    def __post_init__(self):
        if self.chart_palette is None:
            self.chart_palette = [
                "#1E88E5", "#2E7D32", "#F57F17", "#C62828", "#6A1B9A",
                "#00695C", "#D84315", "#455A64", "#3949AB", "#00838F"
            ]
        if self.chart_palette_qual is None:
            self.chart_palette_qual = [
                "#1E88E5", "#43A047", "#FDD835", "#E53935", "#8E24AA",
                "#00ACC1", "#FB8C00", "#546E7A", "#3949AB", "#00897B"
            ]

THEME = Theme()

# Plotly template
PLOTLY_TEMPLATE = {
    "layout": {
        "font": {"family": THEME.font_family, "size": 12, "color": THEME.grey_800},
        "title": {"font": {"family": THEME.font_family, "size": 16, "color": THEME.navy}, "x": 0.02, "xanchor": "left"},
        "plot_bgcolor": THEME.white,
        "paper_bgcolor": THEME.white,
        "margin": {"l": 60, "r": 30, "t": 60, "b": 50},
        "xaxis": {
            "gridcolor": THEME.grey_200,
            "linecolor": THEME.grey_300,
            "tickfont": {"size": 11, "color": THEME.grey_700},
            "title": {"font": {"size": 12, "color": THEME.grey_700}},
            "zerolinecolor": THEME.grey_300,
        },
        "yaxis": {
            "gridcolor": THEME.grey_200,
            "linecolor": THEME.grey_300,
            "tickfont": {"size": 11, "color": THEME.grey_700},
            "title": {"font": {"size": 12, "color": THEME.grey_700}},
            "zerolinecolor": THEME.grey_300,
        },
        "legend": {
            "font": {"size": 11, "color": THEME.grey_700},
            "bgcolor": "rgba(255,255,255,0.9)",
            "bordercolor": THEME.grey_300,
            "borderwidth": 1,
        },
        "colorway": THEME.chart_palette,
        "hoverlabel": {
            "font": {"family": THEME.font_family, "size": 12},
            "bgcolor": THEME.white,
            "bordercolor": THEME.grey_300,
        },
        "shapedefaults": {"line": {"color": THEME.blue}},
        "annotationdefaults": {"font": {"family": THEME.font_family, "size": 12, "color": THEME.grey_800}},
    }
}

# KPI card style
KPI_CARD_STYLE = """
<style>
.kpi-card {
    background: white;
    border-radius: 12px;
    padding: 20px 24px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    border: 1px solid #EEEEEE;
    transition: box-shadow 0.2s, transform 0.2s;
}
.kpi-card:hover {
    box-shadow: 0 6px 16px rgba(0,0,0,0.1);
    transform: translateY(-2px);
}
.kpi-label {
    font-size: 13px;
    color: #757575;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 6px;
}
.kpi-value {
    font-size: 28px;
    font-weight: 700;
    color: #0B1D3A;
    line-height: 1.2;
}
.kpi-delta {
    font-size: 12px;
    margin-top: 6px;
    display: flex;
    align-items: center;
    gap: 4px;
}
.kpi-delta.positive { color: #2E7D32; }
.kpi-delta.negative { color: #C62828; }
.kpi-delta.neutral { color: #757575; }
.section-header {
    font-size: 20px;
    font-weight: 700;
    color: #0B1D3A;
    margin-bottom: 4px;
}
.section-subheader {
    font-size: 13px;
    color: #757575;
    margin-bottom: 20px;
}
.chart-container {
    background: white;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    border: 1px solid #EEEEEE;
    margin-bottom: 20px;
}
.empty-state {
    background: #FAFAFA;
    border: 1px dashed #E0E0E0;
    border-radius: 12px;
    padding: 40px;
    text-align: center;
    color: #757575;
}
.empty-state-icon {
    font-size: 48px;
    margin-bottom: 16px;
    opacity: 0.5;
}
.insight-card {
    background: white;
    border-left: 4px solid #1E88E5;
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 12px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.insight-card.warning { border-left-color: #F57F17; }
.insight-card.success { border-left-color: #2E7D32; }
.insight-card.danger { border-left-color: #C62828; }
.insight-title { font-weight: 600; color: #0B1D3A; margin-bottom: 4px; }
.insight-metric { font-size: 13px; color: #1E88E5; font-weight: 500; margin-bottom: 4px; }
.insight-detail { font-size: 13px; color: #616161; }
.data-source-badge {
    display: inline-block;
    font-size: 11px;
    background: #E3F2FD;
    color: #1565C0;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 500;
    margin-left: 8px;
}
</style>
"""

def inject_theme():
    import streamlit as st
    st.markdown(KPI_CARD_STYLE, unsafe_allow_html=True)

def kpi_card(label: str, value: str, delta: str | None = None, delta_type: str = "neutral", help_text: str | None = None):
    """Render a KPI card using Streamlit's metric with custom styling."""
    import streamlit as st
    if delta:
        st.metric(label, value, delta=delta, delta_color="normal" if delta_type == "neutral" else ("inverse" if delta_type == "negative" else "normal"), help=help_text)
    else:
        st.metric(label, value, help=help_text)

def section_header(title: str, subtitle: str | None = None):
    import streamlit as st
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="section-subheader">{subtitle}</div>', unsafe_allow_html=True)

def insight_card(title: str, metric: str, detail: str, type_: str = "info"):
    import streamlit as st
    cls = f"insight-card {type_}"
    st.markdown(f'''
    <div class="{cls}">
        <div class="insight-title">{title}</div>
        <div class="insight-metric">{metric}</div>
        <div class="insight-detail">{detail}</div>
    </div>
    ''', unsafe_allow_html=True)

def empty_state(message: str, icon: str = "📊"):
    import streamlit as st
    st.markdown(f'''
    <div class="empty-state">
        <div class="empty-state-icon">{icon}</div>
        <div style="font-size: 16px; font-weight: 500; margin-bottom: 8px;">No Data Available</div>
        <div>{message}</div>
    </div>
    ''', unsafe_allow_html=True)

def chart_container(fig, title: str | None = None, source: str | None = None, period: str | None = None, height: int = 400):
    """Display a Plotly chart in a styled container with metadata."""
    import streamlit as st
    if title:
        meta = []
        if source:
            meta.append(f'<span class="data-source-badge">Source: {source}</span>')
        if period:
            meta.append(f'<span class="data-source-badge">Period: {period}</span>')
        meta_html = " ".join(meta) if meta else ""
        st.markdown(f'<div style="margin-bottom: 8px;"><strong>{title}</strong> {meta_html}</div>', unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})

