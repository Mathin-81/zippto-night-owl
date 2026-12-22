"""
dashboard/app.py
================
Zippto Night Owl — Executive Dashboard
Run with:  streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

# Ensure project root is on the path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard.ui import set_page_config, inject_css, sidebar_filters
from dashboard.data import load_enriched

# ── Page config (must be first Streamlit call) ────────────────────────────────
set_page_config()
inject_css()

# ── Sidebar: navigation ───────────────────────────────────────────────────────
st.sidebar.markdown("# 🦉 Zippto Night Owl")
st.sidebar.markdown("*Executive Analytics Dashboard*")
st.sidebar.markdown("---")

PAGES = {
    "📊 Executive Overview":       "overview",
    "🌙 Night vs Day":             "night_vs_day",
    "💰 Unit Economics":           "unit_economics",
    "👥 Customer Analysis":        "customers",
    "🧪 Experiment Results":       "experiment",
    "🔮 Forecast":                 "forecast",
    "── Bonus Analyses ──":        None,
    "🌅 B1 · Daytime Behaviour":   "b1_customer_analysis",
    "📈 B2 · Demand Forecast":     "b2_forecast_advanced",
    "🗺️ B3 · Profitability Map":   "b3_profitability",
    "🎯 B4 · Segmentation":        "b4_segmentation",
    "🤖 B5 · Ask the Data":        "b5_assistant",
}

# Filter out section dividers from navigation
_nav_options = [k for k, v in PAGES.items() if v is not None]
_nav_dividers = [k for k, v in PAGES.items() if v is None]
page_label = st.sidebar.radio("Navigate", _nav_options, label_visibility="collapsed")
page_key   = PAGES[page_label]

st.sidebar.markdown("---")

# ── Load data (cached) ────────────────────────────────────────────────────────
try:
    data = load_enriched()
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

# ── Sidebar filters (shared across all pages) ─────────────────────────────────
show_exp = page_key in ("experiment", "overview", "customers")
filters  = sidebar_filters(data["oe"], show_exp_group=show_exp)

# ── Page header ───────────────────────────────────────────────────────────────
PAGE_TITLES = {
    "overview":            ("📊 Executive Overview",         "High-level KPIs and night vs day comparison"),
    "night_vs_day":        ("🌙 Night vs Day",                "Hourly demand, GMV, AOV, refund rate, delivery performance, contribution margin"),
    "unit_economics":      ("💰 Unit Economics",              "Margin waterfall, city/hour/store breakdown, fixed cost allocation, break-even"),
    "customers":           ("👥 Customer Analysis",           "Repeat rate, cohort retention, frequency, night vs day-only users"),
    "experiment":          ("🧪 Experiment Results",          "Free delivery RCT — treatment vs control, novelty decay, incremental economics"),
    "forecast":            ("🔮 Demand Forecast",             "4-week night order forecast with confidence intervals by city"),
    "b1_customer_analysis":("🌅 Bonus 1 · Daytime Behaviour", "Do night users also buy more during the day? Pre/post and matched analysis."),
    "b2_forecast_advanced":("📈 Bonus 2 · Demand Forecast",   "SNaive vs MA-7 vs Holt-Winters — 28-day forecast with 95% CI."),
    "b3_profitability":    ("🗺️ Bonus 3 · Profitability Map", "City, hour, store profitability; break-even; rider optimisation."),
    "b4_segmentation":     ("🎯 Bonus 4 · Segmentation",      "RFM + Night behaviour segments with actionable strategies."),
    "b5_assistant":        ("🤖 Bonus 5 · Ask the Data",      "Conversational analytics — pre-validated queries, no arbitrary SQL."),
}

title, subtitle = PAGE_TITLES[page_key]
st.markdown(f"## {title}")
st.caption(subtitle)
st.markdown("---")

# ── Route to page ─────────────────────────────────────────────────────────────
try:
    if page_key == "overview":
        from dashboard.pages.p1_overview import render
    elif page_key == "night_vs_day":
        from dashboard.pages.p2_night_vs_day import render
    elif page_key == "unit_economics":
        from dashboard.pages.p3_unit_economics import render
    elif page_key == "customers":
        from dashboard.pages.p4_customers import render
    elif page_key == "experiment":
        from dashboard.pages.p5_experiment import render
    elif page_key == "forecast":
        from dashboard.pages.p6_forecast import render
    elif page_key == "b1_customer_analysis":
        from dashboard.pages.p7_customer_analysis import render
    elif page_key == "b2_forecast_advanced":
        from dashboard.pages.p8_forecast_advanced import render
    elif page_key == "b3_profitability":
        from dashboard.pages.p9_profitability import render
    elif page_key == "b4_segmentation":
        from dashboard.pages.p10_segmentation import render
    elif page_key == "b5_assistant":
        from dashboard.pages.p11_assistant import render

    render(data, filters)

except Exception as e:
    st.error(f"Error rendering page: {e}")
    with st.expander("Traceback"):
        import traceback
        st.code(traceback.format_exc())

# ── Footer ────────────────────────────────────────────────────────────────────
st.sidebar.markdown("---")
st.sidebar.caption(
    "Data: 316,981 delivered orders · 16 weeks · 4 cities\n\n"
    "Launch: 28 Sep 2026 · Seed: 42"
)
