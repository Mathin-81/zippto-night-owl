"""
dashboard/pages/p6_forecast.py  —  Demand Forecast
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    NIGHT_COL, DAY_COL, CITY_PALETTE, POS_COL, NEG_COL, def_box,
)
from dashboard.data import apply_filters


def _simple_forecast(series: pd.Series, n_weeks: int = 4,
                     ci_width: float = 0.15) -> pd.DataFrame:
    """
    Naive trend forecast: linear regression on weekly totals.
    Returns a DataFrame with week, forecast, ci_lo, ci_hi.
    """
    if len(series) < 3:
        return pd.DataFrame()

    x = np.arange(len(series))
    y = series.values.astype(float)
    coeffs = np.polyfit(x, y, 1)
    slope, intercept = coeffs

    future_x = np.arange(len(series), len(series) + n_weeks)
    forecast  = slope * future_x + intercept
    forecast  = np.maximum(forecast, 0)

    residuals = y - (slope * x + intercept)
    std_err   = residuals.std()

    last_date = series.index[-1]
    future_dates = [last_date + pd.Timedelta(weeks=i + 1) for i in range(n_weeks)]

    return pd.DataFrame({
        "week":     future_dates,
        "forecast": forecast,
        "ci_lo":    np.maximum(forecast - 1.96 * std_err, 0),
        "ci_hi":    forecast + 1.96 * std_err,
    })


def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)

    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    since = oe[oe["is_since_launch"] & oe["is_night"]]

    st.markdown("### Night Demand Forecast")
    def_box(
        "Method: linear trend regression on weekly night order counts. "
        "Confidence intervals = ±1.96 × residual std error. "
        "Forecast horizon: 4 weeks beyond the last observed week."
    )

    if since.empty:
        st.info("No night orders in selection.")
        return

    # ── Overall forecast ──────────────────────────────────────────────────────
    since2 = since.copy()
    since2["week"] = since2["created_at_ist"].dt.to_period("W").dt.start_time
    weekly_actual = since2.groupby("week")["order_id"].count()
    weekly_actual.index = pd.to_datetime(weekly_actual.index)

    forecast_df = _simple_forecast(weekly_actual)

    fig = go.Figure()

    # Actual
    fig.add_trace(go.Scatter(
        x=weekly_actual.index, y=weekly_actual.values,
        name="Actual", mode="lines+markers",
        line=dict(color=NIGHT_COL, width=2),
        marker=dict(size=7),
    ))

    if not forecast_df.empty:
        # CI band
        fig.add_trace(go.Scatter(
            x=pd.concat([forecast_df["week"], forecast_df["week"].iloc[::-1]]),
            y=pd.concat([forecast_df["ci_hi"], forecast_df["ci_lo"].iloc[::-1]]),
            fill="toself", fillcolor="rgba(99,102,241,0.15)",
            line=dict(color="rgba(0,0,0,0)"),
            name="95% CI", showlegend=True,
        ))
        # Forecast line
        fig.add_trace(go.Scatter(
            x=forecast_df["week"], y=forecast_df["forecast"],
            name="Forecast", mode="lines+markers",
            line=dict(color="#a78bfa", width=2, dash="dash"),
            marker=dict(size=7, symbol="diamond"),
        ))

        # Connect actual to forecast
        fig.add_trace(go.Scatter(
            x=[weekly_actual.index[-1], forecast_df["week"].iloc[0]],
            y=[weekly_actual.values[-1], forecast_df["forecast"].iloc[0]],
            mode="lines", line=dict(color="#a78bfa", width=1, dash="dot"),
            showlegend=False,
        ))

    # Launch marker
    fig.add_vline(x="2026-09-28", line_dash="dot", line_color="#f59e0b",
                  annotation_text="Launch", annotation_position="top right",
                  annotation_font_color="#f59e0b")

    fig.update_layout(**base_layout(
        title="Weekly Night Orders: Actual vs 4-Week Forecast",
        xaxis_title="Week", yaxis_title="Night Orders",
    ))
    st.plotly_chart(fig, use_container_width=True)

    # ── Forecast table ────────────────────────────────────────────────────────
    if not forecast_df.empty:
        st.markdown("#### Forecast Values")
        display = forecast_df.copy()
        display["week"]     = display["week"].dt.strftime("%Y-%m-%d")
        display["forecast"] = display["forecast"].round(0).astype(int)
        display["ci_lo"]    = display["ci_lo"].round(0).astype(int)
        display["ci_hi"]    = display["ci_hi"].round(0).astype(int)
        display.columns     = ["Week", "Forecast", "CI Low", "CI High"]
        st.dataframe(display, use_container_width=True, hide_index=True)

    st.markdown("---")

    # ── City-level forecasts ──────────────────────────────────────────────────
    st.markdown("### City-Level Forecasts")

    cities = sorted(since2["city"].dropna().unique())
    if not cities:
        st.info("No city data available.")
        return

    cols = st.columns(min(len(cities), 2))
    for i, city in enumerate(cities):
        city_weekly = (
            since2[since2["city"] == city]
            .groupby("week")["order_id"].count()
        )
        city_weekly.index = pd.to_datetime(city_weekly.index)
        city_fc = _simple_forecast(city_weekly)

        with cols[i % 2]:
            fig_c = go.Figure()
            fig_c.add_trace(go.Scatter(
                x=city_weekly.index, y=city_weekly.values,
                name="Actual", mode="lines+markers",
                line=dict(color=CITY_PALETTE.get(city, NIGHT_COL), width=2),
                marker=dict(size=6),
            ))
            if not city_fc.empty:
                fig_c.add_trace(go.Scatter(
                    x=pd.concat([city_fc["week"], city_fc["week"].iloc[::-1]]),
                    y=pd.concat([city_fc["ci_hi"], city_fc["ci_lo"].iloc[::-1]]),
                    fill="toself",
                    fillcolor=f"rgba(99,102,241,0.12)",
                    line=dict(color="rgba(0,0,0,0)"),
                    name="95% CI",
                ))
                fig_c.add_trace(go.Scatter(
                    x=city_fc["week"], y=city_fc["forecast"],
                    name="Forecast", mode="lines+markers",
                    line=dict(color="#a78bfa", width=2, dash="dash"),
                    marker=dict(size=6, symbol="diamond"),
                ))
            fig_c.update_layout(**base_layout(
                title=f"{city} — Night Orders Forecast",
                xaxis_title="Week", yaxis_title="Night Orders",
                height=320,
            ))
            st.plotly_chart(fig_c, use_container_width=True)

    st.markdown("---")

    # ── Forecast KPIs ─────────────────────────────────────────────────────────
    if not forecast_df.empty:
        st.markdown("### 4-Week Forecast Summary")
        total_fc = forecast_df["forecast"].sum()
        avg_fc   = forecast_df["forecast"].mean()
        last_actual = weekly_actual.iloc[-1]
        trend_pct = (forecast_df["forecast"].iloc[-1] / last_actual - 1) * 100 if last_actual else 0

        c1, c2, c3 = st.columns(3)
        with c1: kpi("Total Forecast Orders (4W)", fmt_num(total_fc))
        with c2: kpi("Avg Weekly Forecast", fmt_num(avg_fc))
        with c3: kpi("Trend vs Last Week", fmt_pct(trend_pct),
                     delta=f"{trend_pct:+.1f}%",
                     delta_color="normal" if trend_pct >= 0 else "inverse")

        def_box(
            "Note: This is a simple linear trend model for directional planning only. "
            "It does not account for seasonality, promotions, or the novelty decay observed "
            "in the experiment. Treat as a lower-bound estimate."
        )
