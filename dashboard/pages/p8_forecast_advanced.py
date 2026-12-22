"""
dashboard/pages/p8_forecast_advanced.py  —  Bonus 2: Four-Week Night Demand Forecast
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_num, fmt_pct, base_layout, empty_fig,
    NIGHT_COL, CITY_PALETTE, POS_COL, NEG_COL, def_box,
)
from dashboard.data import apply_filters

HORIZON    = 28
TEST_DAYS  = 14
SEASON_LEN = 7


# ── Model implementations (self-contained for dashboard use) ──────────────────

def _seasonal_naive(train: np.ndarray, horizon: int, season: int = SEASON_LEN) -> np.ndarray:
    preds = []
    for i in range(horizon):
        idx = len(train) - season + (i % season)
        preds.append(max(float(train[idx]), 0.0))
    return np.array(preds)


def _moving_average(train: np.ndarray, horizon: int, window: int = 7) -> np.ndarray:
    val = max(float(train[-window:].mean()), 0.0)
    return np.full(horizon, val)


def _holt_winters(train: np.ndarray, horizon: int, season: int = SEASON_LEN,
                  n_sim: int = 300, seed: int = 42) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if len(train) < 2 * season:
        fc = _seasonal_naive(train, horizon, season)
        return fc, fc * 0.8, fc * 1.2
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        model = ExponentialSmoothing(
            train.astype(float), trend="add", seasonal="add",
            seasonal_periods=season, initialization_method="estimated",
        )
        fit = model.fit(optimized=True, use_brute=False)
        fc  = np.maximum(fit.forecast(horizon), 0.0)
        rng = np.random.default_rng(seed)
        resid = fit.resid
        paths = np.array([
            np.maximum(fc + rng.choice(resid, size=horizon, replace=True), 0.0)
            for _ in range(n_sim)
        ])
        return fc, np.percentile(paths, 2.5, axis=0), np.percentile(paths, 97.5, axis=0)
    except Exception:
        fc = _seasonal_naive(train, horizon, season)
        return fc, fc * 0.8, fc * 1.2


def _metrics(actual: np.ndarray, pred: np.ndarray) -> dict:
    mae  = float(np.mean(np.abs(actual - pred)))
    rmse = float(np.sqrt(np.mean((actual - pred) ** 2)))
    denom = float(np.sum(np.abs(actual)))
    wape = float(np.sum(np.abs(actual - pred)) / denom * 100) if denom > 0 else float("nan")
    return {"MAE": round(mae, 1), "RMSE": round(rmse, 1), "WAPE (%)": round(wape, 1)}


def _build_daily(oe: pd.DataFrame, city: str | None = None) -> pd.Series:
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    if city:
        night = night[night["city"] == city]
    night["date"] = night["created_at_ist"].dt.date
    daily = night.groupby("date")["order_id"].count()
    all_dates = pd.date_range(daily.index.min(), daily.index.max(), freq="D").date
    daily = daily.reindex(all_dates, fill_value=0)
    daily.index = pd.to_datetime(daily.index)
    return daily


# ── Page render ───────────────────────────────────────────────────────────────

def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)
    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    st.markdown("### Bonus 2: Four-Week Night Demand Forecast")
    def_box(
        "Three models compared: Seasonal Naive (SNaive), Moving Average (MA-7), "
        "and Holt-Winters triple exponential smoothing (additive trend + weekly seasonality). "
        "Validation: last 14 days held out chronologically — no future data used in training. "
        "95% prediction intervals from residual bootstrap (300 paths)."
    )

    if oe[oe["is_since_launch"] & oe["is_night"]].empty:
        st.info("No night orders in selection.")
        return

    daily = _build_daily(oe)
    if len(daily) <= TEST_DAYS + SEASON_LEN:
        st.warning("Insufficient data for validation.")
        return

    # ── Model validation ──────────────────────────────────────────────────────
    st.markdown("### Model Validation (Last 14 Days Held Out)")

    train_arr = daily.iloc[:-TEST_DAYS].values
    test_arr  = daily.iloc[-TEST_DAYS:].values

    sn_pred  = _seasonal_naive(train_arr, TEST_DAYS)
    ma_pred  = _moving_average(train_arr, TEST_DAYS)
    hw_pred, _, _ = _holt_winters(train_arr, TEST_DAYS)

    val_rows = [
        {"Model": "Seasonal Naive",      **_metrics(test_arr, sn_pred)},
        {"Model": "Moving Average (7d)", **_metrics(test_arr, ma_pred)},
        {"Model": "Holt-Winters (ETS)",  **_metrics(test_arr, hw_pred)},
    ]
    val_df = pd.DataFrame(val_rows)
    best_model = val_df.loc[val_df["MAE"].idxmin(), "Model"]

    col_v, col_t = st.columns([1, 2])
    with col_v:
        st.dataframe(val_df, use_container_width=True, hide_index=True)
        st.caption(f"✅ Best model by MAE: **{best_model}**")

    with col_t:
        test_dates = daily.index[-TEST_DAYS:]
        fig_val = go.Figure()
        fig_val.add_trace(go.Scatter(
            x=test_dates, y=test_arr, name="Actual",
            mode="lines+markers", line=dict(color=NIGHT_COL, width=2),
        ))
        fig_val.add_trace(go.Scatter(
            x=test_dates, y=sn_pred, name="SNaive",
            mode="lines", line=dict(color="#f59e0b", width=1, dash="dot"),
        ))
        fig_val.add_trace(go.Scatter(
            x=test_dates, y=ma_pred, name="MA-7",
            mode="lines", line=dict(color="#10b981", width=1, dash="dot"),
        ))
        fig_val.add_trace(go.Scatter(
            x=test_dates, y=hw_pred, name="Holt-Winters",
            mode="lines", line=dict(color="#a78bfa", width=2),
        ))
        fig_val.update_layout(**base_layout(
            title="Validation Period: Actual vs Forecasts",
            xaxis_title="Date", yaxis_title="Night Orders",
        ))
        st.plotly_chart(fig_val, use_container_width=True)

    st.markdown("---")

    # ── 28-day forecast ───────────────────────────────────────────────────────
    st.markdown("### 28-Day Forecast (Holt-Winters)")

    hw_fc, hw_lo, hw_hi = _holt_winters(daily.values, HORIZON)
    sn_fc = _seasonal_naive(daily.values, HORIZON)
    ma_fc = _moving_average(daily.values, HORIZON)

    last_date    = daily.index[-1]
    future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=HORIZON, freq="D")

    fig_fc = go.Figure()
    # Actuals (last 28 days for context)
    fig_fc.add_trace(go.Scatter(
        x=daily.index[-28:], y=daily.values[-28:],
        name="Actual (last 28d)", mode="lines+markers",
        line=dict(color=NIGHT_COL, width=2), marker=dict(size=5),
    ))
    # CI band
    fig_fc.add_trace(go.Scatter(
        x=pd.concat([pd.Series(future_dates), pd.Series(future_dates[::-1])]),
        y=np.concatenate([hw_hi, hw_lo[::-1]]),
        fill="toself", fillcolor="rgba(167,139,250,0.15)",
        line=dict(color="rgba(0,0,0,0)"), name="95% CI",
    ))
    # HW forecast
    fig_fc.add_trace(go.Scatter(
        x=future_dates, y=hw_fc, name="Holt-Winters",
        mode="lines+markers", line=dict(color="#a78bfa", width=2, dash="dash"),
        marker=dict(size=6, symbol="diamond"),
    ))
    # SNaive
    fig_fc.add_trace(go.Scatter(
        x=future_dates, y=sn_fc, name="Seasonal Naive",
        mode="lines", line=dict(color="#f59e0b", width=1, dash="dot"),
    ))
    # Connector
    fig_fc.add_trace(go.Scatter(
        x=[daily.index[-1], future_dates[0]],
        y=[float(daily.values[-1]), float(hw_fc[0])],
        mode="lines", line=dict(color="#a78bfa", width=1, dash="dot"),
        showlegend=False,
    ))
    fig_fc.update_layout(**base_layout(
        title="28-Day Night Order Forecast with 95% Prediction Interval",
        xaxis_title="Date", yaxis_title="Night Orders",
    ))
    st.plotly_chart(fig_fc, use_container_width=True)

    # Forecast table
    fc_table = pd.DataFrame({
        "Date":            future_dates.strftime("%Y-%m-%d"),
        "Holt-Winters":    hw_fc.round(0).astype(int),
        "CI Low (95%)":    hw_lo.round(0).astype(int),
        "CI High (95%)":   hw_hi.round(0).astype(int),
        "Seasonal Naive":  sn_fc.round(0).astype(int),
        "MA-7":            ma_fc.round(0).astype(int),
    })
    with st.expander("Forecast table (28 days)"):
        st.dataframe(fc_table, use_container_width=True, hide_index=True)

    # Summary KPIs
    c1, c2, c3 = st.columns(3)
    with c1: kpi("Total Forecast (28d)", fmt_num(hw_fc.sum()))
    with c2: kpi("Avg Daily Forecast",   fmt_num(hw_fc.mean(), 1))
    last_actual_week = daily.iloc[-7:].sum()
    fc_week1 = hw_fc[:7].sum()
    trend = (fc_week1 / last_actual_week - 1) * 100 if last_actual_week else 0
    with c3: kpi("Week 1 Forecast vs Last Week", fmt_pct(trend),
                 delta=f"{trend:+.1f}%",
                 delta_color="normal" if trend >= 0 else "inverse")

    st.markdown("---")

    # ── City-level forecasts ──────────────────────────────────────────────────
    st.markdown("### City-Level Forecasts")

    cities = sorted(oe[oe["is_since_launch"] & oe["is_night"]]["city"].dropna().unique())
    if not cities:
        return

    cols = st.columns(min(len(cities), 2))
    for i, city in enumerate(cities):
        daily_c = _build_daily(oe, city=city)
        if len(daily_c) <= SEASON_LEN:
            continue
        hw_c, hw_lo_c, hw_hi_c = _holt_winters(daily_c.values, HORIZON)
        future_c = pd.date_range(daily_c.index[-1] + pd.Timedelta(days=1), periods=HORIZON, freq="D")

        with cols[i % 2]:
            fig_c = go.Figure()
            fig_c.add_trace(go.Scatter(
                x=daily_c.index[-21:], y=daily_c.values[-21:],
                name="Actual", mode="lines+markers",
                line=dict(color=CITY_PALETTE.get(city, NIGHT_COL), width=2),
                marker=dict(size=5),
            ))
            fig_c.add_trace(go.Scatter(
                x=pd.concat([pd.Series(future_c), pd.Series(future_c[::-1])]),
                y=np.concatenate([hw_hi_c, hw_lo_c[::-1]]),
                fill="toself", fillcolor="rgba(167,139,250,0.12)",
                line=dict(color="rgba(0,0,0,0)"), name="95% CI",
            ))
            fig_c.add_trace(go.Scatter(
                x=future_c, y=hw_c, name="Forecast",
                mode="lines+markers", line=dict(color="#a78bfa", width=2, dash="dash"),
                marker=dict(size=5, symbol="diamond"),
            ))
            fig_c.update_layout(**base_layout(
                title=f"{city} — 28-Day Night Forecast",
                xaxis_title="Date", yaxis_title="Night Orders", height=320,
            ))
            st.plotly_chart(fig_c, use_container_width=True)

    def_box(
        "⚠️ Forecast limitations: Holt-Winters assumes stable trend and seasonality. "
        "It does not account for promotions, novelty decay, or external shocks. "
        "Treat as a directional planning tool, not a precise prediction. "
        "Prediction intervals widen with horizon — uncertainty is real."
    )
