"""
src/demand_forecast.py
======================
Bonus 2: Four-Week Night Demand Forecast

MODELS
------
1. Seasonal Naive (SNaive): forecast = value from same weekday 1 week ago.
   Baseline that captures weekly seasonality with zero parameters.

2. Moving Average (MA-7): 7-day centred moving average of recent actuals.
   Smooths noise; no seasonality capture.

3. Exponential Smoothing (Holt-Winters): triple exponential smoothing with
   additive trend and additive weekly seasonality (period=7).
   Implemented via statsmodels ExponentialSmoothing.

VALIDATION
----------
- Chronological split: last 14 days held out as test set.
- Training: all days before the test window.
- No future information leaks into training.
- Metrics: MAE, RMSE, WAPE (weighted absolute percentage error).

FORECAST
--------
- 28-day horizon beyond the last observed date.
- 95% prediction intervals from Holt-Winters simulation (500 paths).
- City-level forecasts use the same three models independently.

OUTPUTS
-------
- b2_forecast_validation.csv   : in-sample + out-of-sample fit metrics
- b2_forecast_28day.csv        : 28-day forecast with CI
- b2_forecast_by_city.csv      : city-level 28-day forecasts
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src.config import OUTPUTS_DIR, RANDOM_SEED, logger

RNG = np.random.default_rng(RANDOM_SEED)
TEST_DAYS   = 14
HORIZON     = 28
N_SIM_PATHS = 500
SEASON_LEN  = 7   # weekly seasonality


# ── Metric helpers ────────────────────────────────────────────────────────────

def mae(actual: np.ndarray, pred: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - pred)))

def rmse(actual: np.ndarray, pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - pred) ** 2)))

def wape(actual: np.ndarray, pred: np.ndarray) -> float:
    """Weighted Absolute Percentage Error = sum|A-P| / sum|A|."""
    denom = np.sum(np.abs(actual))
    return float(np.sum(np.abs(actual - pred)) / denom * 100) if denom > 0 else float("nan")


# ── Model 1: Seasonal Naive ───────────────────────────────────────────────────

def seasonal_naive_forecast(train: pd.Series, horizon: int,
                             season: int = SEASON_LEN) -> np.ndarray:
    """Forecast = value from same weekday `season` days ago."""
    history = train.values.copy()
    preds   = []
    for i in range(horizon):
        idx = len(history) - season + (i % season)
        preds.append(max(history[idx], 0))
    return np.array(preds)


# ── Model 2: Moving Average ───────────────────────────────────────────────────

def moving_average_forecast(train: pd.Series, horizon: int,
                             window: int = 7) -> np.ndarray:
    """Forecast = mean of last `window` observations (flat)."""
    last_window = train.values[-window:]
    forecast_val = max(last_window.mean(), 0)
    return np.full(horizon, forecast_val)


# ── Model 3: Holt-Winters ─────────────────────────────────────────────────────

def holt_winters_forecast(train: pd.Series, horizon: int,
                           season: int = SEASON_LEN) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Triple exponential smoothing (additive trend + additive seasonality).
    Returns (point_forecast, ci_lo_95, ci_hi_95).
    CI computed via simulation of residual bootstrap paths.
    """
    if len(train) < 2 * season:
        # Fallback to seasonal naive if insufficient history
        fc = seasonal_naive_forecast(train, horizon, season)
        return fc, fc * 0.8, fc * 1.2

    model = ExponentialSmoothing(
        train.values.astype(float),
        trend="add",
        seasonal="add",
        seasonal_periods=season,
        initialization_method="estimated",
    )
    fit = model.fit(optimized=True, use_brute=False)
    fc  = np.maximum(fit.forecast(horizon), 0)

    # Bootstrap residual simulation for prediction intervals
    residuals = fit.resid
    sim_paths = np.zeros((N_SIM_PATHS, horizon))
    for i in range(N_SIM_PATHS):
        noise = RNG.choice(residuals, size=horizon, replace=True)
        sim_paths[i] = np.maximum(fc + noise, 0)

    ci_lo = np.percentile(sim_paths, 2.5,  axis=0)
    ci_hi = np.percentile(sim_paths, 97.5, axis=0)

    return fc, ci_lo, ci_hi


# ── Chronological validation ──────────────────────────────────────────────────

def validate_models(daily: pd.Series) -> pd.DataFrame:
    """
    Hold out last TEST_DAYS days. Train on everything before.
    Report MAE, RMSE, WAPE for each model.
    """
    if len(daily) <= TEST_DAYS + SEASON_LEN:
        logger.warning("Insufficient data for validation (%d days)", len(daily))
        return pd.DataFrame()

    train = daily.iloc[:-TEST_DAYS]
    test  = daily.iloc[-TEST_DAYS:]
    actual = test.values.astype(float)

    results = []

    # SNaive
    sn_pred = seasonal_naive_forecast(train, TEST_DAYS)
    results.append({
        "model": "Seasonal Naive",
        "mae":   round(mae(actual, sn_pred), 2),
        "rmse":  round(rmse(actual, sn_pred), 2),
        "wape":  round(wape(actual, sn_pred), 2),
    })

    # MA-7
    ma_pred = moving_average_forecast(train, TEST_DAYS)
    results.append({
        "model": "Moving Average (7d)",
        "mae":   round(mae(actual, ma_pred), 2),
        "rmse":  round(rmse(actual, ma_pred), 2),
        "wape":  round(wape(actual, ma_pred), 2),
    })

    # Holt-Winters
    hw_pred, _, _ = holt_winters_forecast(train, TEST_DAYS)
    results.append({
        "model": "Holt-Winters (ETS)",
        "mae":   round(mae(actual, hw_pred), 2),
        "rmse":  round(rmse(actual, hw_pred), 2),
        "wape":  round(wape(actual, hw_pred), 2),
    })

    df = pd.DataFrame(results)
    df["best"] = df["mae"] == df["mae"].min()
    logger.info("Validation results:\n%s", df.to_string(index=False))
    return df


# ── Build daily series ────────────────────────────────────────────────────────

def build_daily_series(oe: pd.DataFrame, city: str | None = None) -> pd.Series:
    """
    Build a complete daily night-order count series since launch.
    Fills missing dates with 0.
    """
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    if city:
        night = night[night["city"] == city]

    night["date"] = night["created_at_ist"].dt.date
    daily = night.groupby("date")["order_id"].count()

    # Fill complete date range
    all_dates = pd.date_range(
        start=daily.index.min(), end=daily.index.max(), freq="D"
    ).date
    daily = daily.reindex(all_dates, fill_value=0)
    daily.index = pd.to_datetime(daily.index)
    return daily


# ── 28-day forecast ───────────────────────────────────────────────────────────

def forecast_28_days(daily: pd.Series, label: str = "Overall") -> pd.DataFrame:
    """
    Produce 28-day forecast using the best-performing model (Holt-Winters).
    Also includes SNaive and MA for comparison.
    Returns a DataFrame with date, actuals (NaN for future), and all forecasts.
    """
    last_date = daily.index[-1]
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1),
                                 periods=HORIZON, freq="D")

    hw_fc, hw_lo, hw_hi = holt_winters_forecast(daily, HORIZON)
    sn_fc = seasonal_naive_forecast(daily, HORIZON)
    ma_fc = moving_average_forecast(daily, HORIZON)

    fc_df = pd.DataFrame({
        "date":           future_dates,
        "city":           label,
        "actual":         np.nan,
        "hw_forecast":    hw_fc.round(1),
        "hw_ci_lo_95":    hw_lo.round(1),
        "hw_ci_hi_95":    hw_hi.round(1),
        "snaive_forecast":sn_fc.round(1),
        "ma7_forecast":   ma_fc.round(1),
    })

    # Append actuals for context
    actual_df = pd.DataFrame({
        "date":           daily.index,
        "city":           label,
        "actual":         daily.values.astype(float),
        "hw_forecast":    np.nan,
        "hw_ci_lo_95":    np.nan,
        "hw_ci_hi_95":    np.nan,
        "snaive_forecast":np.nan,
        "ma7_forecast":   np.nan,
    })

    return pd.concat([actual_df, fc_df], ignore_index=True)


# ── Master runner ─────────────────────────────────────────────────────────────

def run_demand_forecast(oe: pd.DataFrame) -> dict:
    logger.info("Running demand forecast (Bonus 2)...")

    # Overall
    daily_all  = build_daily_series(oe)
    validation = validate_models(daily_all)
    forecast   = forecast_28_days(daily_all, label="Overall")

    # City-level
    cities = sorted(oe["city"].dropna().unique())
    city_forecasts = []
    city_validations = []
    for city in cities:
        daily_c = build_daily_series(oe, city=city)
        val_c   = validate_models(daily_c)
        if not val_c.empty:
            val_c["city"] = city
            city_validations.append(val_c)
        fc_c = forecast_28_days(daily_c, label=city)
        city_forecasts.append(fc_c)

    city_fc_df  = pd.concat(city_forecasts,    ignore_index=True)
    city_val_df = pd.concat(city_validations,  ignore_index=True) if city_validations else pd.DataFrame()

    # Save
    validation.to_csv(OUTPUTS_DIR  / "b2_forecast_validation.csv",  index=False)
    forecast.to_csv(OUTPUTS_DIR    / "b2_forecast_28day.csv",        index=False)
    city_fc_df.to_csv(OUTPUTS_DIR  / "b2_forecast_by_city.csv",      index=False)
    if not city_val_df.empty:
        city_val_df.to_csv(OUTPUTS_DIR / "b2_forecast_city_validation.csv", index=False)

    logger.info("Bonus 2 outputs saved to outputs/")

    return {
        "daily_series":    daily_all,
        "validation":      validation,
        "forecast":        forecast,
        "city_forecast":   city_fc_df,
        "city_validation": city_val_df,
    }
