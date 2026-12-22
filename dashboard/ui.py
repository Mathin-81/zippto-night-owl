"""
dashboard/ui.py
===============
Shared UI utilities: colours, KPI cards, sidebar filters, Plotly theme.
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import date

# ── Colour palette ────────────────────────────────────────────────────────────
NIGHT_COL  = "#6366f1"   # indigo
DAY_COL    = "#f59e0b"   # amber
POS_COL    = "#10b981"   # emerald
NEG_COL    = "#ef4444"   # red
NEUTRAL    = "#64748b"   # slate
FREE_COL   = "#8b5cf6"   # violet
CTRL_COL   = "#06b6d4"   # cyan

CITY_PALETTE = {
    "Bengaluru": "#6366f1",
    "Mumbai":    "#f59e0b",
    "Gurugram":  "#10b981",
    "Hyderabad": "#ef4444",
}

PLOTLY_TEMPLATE = "plotly_dark"

PERIOD_COLORS = {"Night": NIGHT_COL, "Day": DAY_COL}

# ── Page config ───────────────────────────────────────────────────────────────

def set_page_config():
    st.set_page_config(
        page_title="Zippto Night Owl",
        page_icon="🦉",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def inject_css():
    st.markdown("""
    <style>
    /* Metric cards */
    [data-testid="metric-container"] {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 12px 16px;
    }
    [data-testid="metric-container"] label {
        font-size: 0.72rem !important;
        color: #94a3b8 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        font-size: 1.5rem !important;
        font-weight: 700;
    }
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #0f172a;
    }
    /* Page background */
    .stApp { background: #0f172a; }
    /* Divider */
    hr { border-color: #1e293b; }
    /* Tooltip definition boxes */
    .def-box {
        background: #1e293b;
        border-left: 3px solid #6366f1;
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 0.8rem;
        color: #94a3b8;
        margin-bottom: 8px;
    }
    </style>
    """, unsafe_allow_html=True)


# ── KPI card ──────────────────────────────────────────────────────────────────

def kpi(label: str, value: str, delta: str | None = None,
        delta_color: str = "normal", help: str | None = None):
    st.metric(label=label, value=value, delta=delta,
              delta_color=delta_color, help=help)


def fmt_inr(v: float, decimals: int = 0) -> str:
    if abs(v) >= 1e7:
        return f"₹{v/1e7:.1f}Cr"
    if abs(v) >= 1e5:
        return f"₹{v/1e5:.1f}L"
    return f"₹{v:,.{decimals}f}"


def fmt_pct(v: float, decimals: int = 1) -> str:
    return f"{v:.{decimals}f}%"


def fmt_num(v: float, decimals: int = 0) -> str:
    if abs(v) >= 1e6:
        return f"{v/1e6:.1f}M"
    if abs(v) >= 1e3:
        return f"{v/1e3:.1f}K"
    return f"{v:,.{decimals}f}"


# ── Sidebar filters ───────────────────────────────────────────────────────────

def sidebar_filters(oe: pd.DataFrame, show_exp_group: bool = True) -> dict:
    st.sidebar.markdown("## 🔍 Filters")

    cities = sorted(oe["city"].dropna().unique().tolist())
    sel_cities = st.sidebar.multiselect("City", cities, default=cities,
                                        key="f_city")

    min_dt = oe["created_at_ist"].dt.date.min()
    max_dt = oe["created_at_ist"].dt.date.max()
    date_range = st.sidebar.date_input(
        "Date range", value=(min_dt, max_dt),
        min_value=min_dt, max_value=max_dt, key="f_date"
    )
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        lo, hi = date_range
    else:
        lo, hi = min_dt, max_dt

    period = st.sidebar.radio("Period", ["All", "Night", "Day"],
                               horizontal=True, key="f_period")

    hour_bands = sorted(oe["hour_band"].dropna().astype(str).unique().tolist())
    # Preserve logical order
    band_order = ["Night (00-03)", "Shoulder (04-05)", "Morning (06-11)",
                  "Afternoon (12-17)", "Evening (18-21)", "Late (22-23)"]
    hour_bands = [b for b in band_order if b in hour_bands]
    sel_bands = st.sidebar.multiselect("Hour band", hour_bands,
                                       default=hour_bands, key="f_band")

    stores = sorted(oe["store_id"].dropna().unique().tolist())
    sel_stores = st.sidebar.multiselect("Store", stores, default=stores,
                                        key="f_store")

    exp_group = "All"
    if show_exp_group:
        exp_group = st.sidebar.radio(
            "Experiment group", ["All", "free_delivery", "control"],
            horizontal=True, key="f_exp"
        )

    st.sidebar.markdown("---")
    st.sidebar.caption("Filters apply to all charts on this page.")

    return dict(
        cities=sel_cities,
        date_range=(lo, hi),
        period=period,
        hour_bands=sel_bands,
        stores=sel_stores,
        exp_group=exp_group,
    )


# ── Plotly helpers ────────────────────────────────────────────────────────────

def base_layout(**kwargs) -> dict:
    defaults = dict(
        template=PLOTLY_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#e2e8f0"),
        margin=dict(l=40, r=20, t=40, b=40),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#334155"),
    )
    defaults.update(kwargs)
    return defaults


def empty_fig(msg: str = "No data for selected filters") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, xref="paper", yref="paper",
                       x=0.5, y=0.5, showarrow=False,
                       font=dict(size=14, color="#64748b"))
    fig.update_layout(**base_layout())
    return fig


def def_box(text: str):
    st.markdown(f'<div class="def-box">{text}</div>', unsafe_allow_html=True)
