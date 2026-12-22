"""
unit_economics.py
=================
Contribution margin calculation for Zippto Night Owl.

FORMULAS (sourced directly from cost_sheet.json and questions.md):
-------------------------------------------------------------------
net_revenue      = 0.22 * (gmv - discount) + delivery_fee
rider_cost       = cost_rider_by_hour[hour]          (hour = created_at_ist.hour)
packaging_cost   = 7.00  (per order, all orders)
night_store_cost = 2300 / orders_in_that_store_night  (night-enabled stores only,
                   every calendar night since launch 28-Sep-2026, hours 00:00-03:59 IST)
refund_gmv       = abs(refund.gmv) for refunds whose parent_order_id is in delivered orders
                   (partial refunds are the norm: refund |gmv| <= original gmv)

contribution_margin = net_revenue - rider_cost - packaging_cost - night_store_cost

ALLOCATION ASSUMPTIONS & AMBIGUITIES DOCUMENTED:
-------------------------------------------------
A1. "spread over that store-night's orders" (cost_sheet notes) is interpreted as:
    night orders (00:00-03:59 IST) placed at that store on that calendar night.
    Only night-enabled stores incur this cost.
    Confirmed: no non-night-enabled store appears in night orders.

A2. Night store cost applies to EVERY calendar night since launch (28 Sep 2026),
    including nights with zero orders at a given store.
    Actual data: all 896 store-nights (16 stores × 56 nights) have ≥10 orders.
    Zero-order store-nights = 0 in this dataset. Grid is built regardless.

A3. Refunds are PARTIAL (5,641 of 5,677 since-launch refunds are partial).
    Net GMV = gmv - discount - refund_amount_abs (where refund_amount_abs <= gmv).
    Net revenue uses net_gmv in place of (gmv - discount) for refunded orders.
    For non-refunded orders: net_revenue = 0.22 * (gmv - discount) + delivery_fee.
    For refunded orders:     net_revenue = 0.22 * (gmv - discount - refund_abs) + delivery_fee.
    Rider cost, packaging, and night store cost are NOT reversed on refunded orders
    (costs were already incurred at delivery time).

A4. Day orders at night-enabled stores do NOT incur night store cost.
    Night store cost is a fixed cost of operating the 00:00-04:00 window.

SENSITIVITY ANALYSIS:
---------------------
Night store cost per order varies with volume. We compute:
  - Base case: actual observed orders per store-night
  - Low volume: 50% of actual (simulates demand drop)
  - High volume: 150% of actual (simulates demand growth)
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

from src.config import PROCESSED_DIR, RAW_FILES, OUTPUTS_DIR, logger

LAUNCH_DT = pd.Timestamp("2026-09-28")


# ── Load cost parameters ──────────────────────────────────────────────────────

def load_cost_params() -> tuple[dict, pd.DataFrame]:
    with open(RAW_FILES["cost_sheet"], encoding="utf-8") as f:
        cs = json.load(f)
    cost_rider = pd.read_csv(RAW_FILES["cost_rider"]).set_index("hour")["rider_cost_per_order"]
    return cs, cost_rider


# ── Step 1: Build the store × night grid ─────────────────────────────────────

def build_store_night_grid(
    orders: pd.DataFrame,
    stores: pd.DataFrame,
    cost_per_store_night: float,
) -> pd.DataFrame:
    """
    Build a complete grid of (store_id, night_date) for every night-enabled store
    for every calendar night since launch. Includes zero-order nights.

    Returns a DataFrame with columns:
        store_id, night_date, night_orders, total_store_cost, cost_per_order
    """
    night_enabled = stores[stores["night_enabled"]]["store_id"].tolist()

    # Calendar nights: every date from launch to last order date
    last_date = orders["created_at_ist"].max().date()
    all_nights = pd.date_range(start=LAUNCH_DT.date(), end=last_date, freq="D").date

    # Full grid
    grid = pd.DataFrame(
        [(s, n) for s in night_enabled for n in all_nights],
        columns=["store_id", "night_date"],
    )

    # Actual night orders per store-night
    night_orders = orders[orders["is_night"] & orders["is_since_launch"]].copy()
    night_orders["night_date"] = night_orders["created_at_ist"].dt.date
    actual = (
        night_orders.groupby(["store_id", "night_date"])["order_id"]
        .count()
        .reset_index(name="night_orders")
    )

    grid = grid.merge(actual, on=["store_id", "night_date"], how="left")
    grid["night_orders"] = grid["night_orders"].fillna(0).astype(int)
    grid["total_store_cost"] = cost_per_store_night
    # cost_per_order = 0 when no orders (cost is unallocatable; absorbed at aggregate level)
    grid["cost_per_order"] = np.where(
        grid["night_orders"] > 0,
        cost_per_store_night / grid["night_orders"],
        np.nan,  # zero-order nights: cost exists but cannot be allocated per-order
    )

    logger.info(
        "Store-night grid: %d rows | %d zero-order nights | total cost INR %.0f",
        len(grid),
        (grid["night_orders"] == 0).sum(),
        grid["total_store_cost"].sum(),
    )
    return grid


# ── Step 2: Attach refund amounts to parent orders ────────────────────────────

def attach_refunds(orders: pd.DataFrame, refunds: pd.DataFrame) -> pd.DataFrame:
    """
    Join refund amounts to their parent delivered orders.
    refund_abs = absolute value of refund GMV (partial refunds are the norm).
    Orders with no refund get refund_abs = 0.
    """
    ref_agg = (
        refunds.groupby("parent_order_id")["gmv"]
        .sum()
        .abs()
        .reset_index(name="refund_abs")
    )
    orders = orders.merge(ref_agg, left_on="order_id", right_on="parent_order_id", how="left")
    orders["refund_abs"] = orders["refund_abs"].fillna(0.0)
    orders.drop(columns=["parent_order_id"], errors="ignore", inplace=True)
    return orders


# ── Step 3: Attach night store cost per order ─────────────────────────────────

def attach_night_store_cost(orders: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    """
    For night orders at night-enabled stores since launch, attach the allocated
    night store cost per order from the grid.
    All other orders get night_store_cost_per_order = 0.
    """
    night_lookup = grid[["store_id", "night_date", "cost_per_order"]].copy()
    night_lookup = night_lookup.rename(columns={"cost_per_order": "night_store_cost_per_order"})

    orders = orders.copy()
    orders["night_date"] = orders["created_at_ist"].dt.date

    orders = orders.merge(night_lookup, on=["store_id", "night_date"], how="left")
    # Only night orders at night-enabled stores since launch get this cost
    orders["night_store_cost_per_order"] = np.where(
        orders["is_night"] & orders["is_since_launch"],
        orders["night_store_cost_per_order"].fillna(0.0),
        0.0,
    )
    orders.drop(columns=["night_date"], inplace=True)
    return orders


# ── Step 4: Calculate all unit economics columns ──────────────────────────────

def calculate_unit_economics(
    orders: pd.DataFrame,
    cost_sheet: dict,
    cost_rider: pd.Series,
) -> pd.DataFrame:
    """
    Add all unit economics columns to the orders DataFrame.

    Columns added:
        hour, gross_margin_rate, net_gmv, net_revenue,
        rider_cost, packaging_cost, contribution_margin,
        period, hour_band
    """
    df = orders.copy()

    gm_rate = cost_sheet["gross_margin_on_goods"]       # 0.22
    pkg     = cost_sheet["packaging_cost_per_order"]    # 7.0

    df["hour"] = df["created_at_ist"].dt.hour

    # Net GMV: GMV minus discount minus any partial refund
    df["net_gmv"] = df["gmv"] - df["discount"] - df["refund_abs"]

    # Net revenue (formula from cost_sheet.json notes)
    # = 22% * (GMV - discount - refund_abs) + delivery_fee
    df["net_revenue"] = gm_rate * df["net_gmv"] + df["delivery_fee"]

    # Rider cost: hour-specific rate
    df["rider_cost"] = df["hour"].map(cost_rider)

    # Packaging cost: flat per order
    df["packaging_cost"] = pkg

    # Contribution margin
    df["contribution_margin"] = (
        df["net_revenue"]
        - df["rider_cost"]
        - df["packaging_cost"]
        - df["night_store_cost_per_order"]
    )

    # Labels
    df["period"] = df["is_night"].map({True: "Night", False: "Day"})
    df["hour_band"] = pd.cut(
        df["hour"],
        bins=[-1, 3, 5, 11, 17, 21, 23],
        labels=["Night (00-03)", "Shoulder (04-05)", "Morning (06-11)",
                "Afternoon (12-17)", "Evening (18-21)", "Late (22-23)"],
    )

    return df


# ── Step 5: Aggregate summaries ───────────────────────────────────────────────

def summarise(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    since = df[df["is_since_launch"]].copy()
    agg = since.groupby(group_cols).agg(
        orders          = ("order_id",               "count"),
        total_gmv       = ("gmv",                    "sum"),
        total_discount  = ("discount",               "sum"),
        total_refund    = ("refund_abs",             "sum"),
        total_net_gmv   = ("net_gmv",                "sum"),
        total_net_rev   = ("net_revenue",            "sum"),
        total_rider     = ("rider_cost",             "sum"),
        total_packaging = ("packaging_cost",         "sum"),
        total_store_cost= ("night_store_cost_per_order", "sum"),
        total_cm        = ("contribution_margin",    "sum"),
        avg_gmv         = ("gmv",                    "mean"),
        avg_net_rev     = ("net_revenue",            "mean"),
        avg_rider       = ("rider_cost",             "mean"),
        avg_cm          = ("contribution_margin",    "mean"),
    ).round(2).reset_index()
    agg["cm_margin_pct"] = (agg["total_cm"] / agg["total_net_rev"] * 100).round(2)
    return agg


# ── Step 6: Waterfall data ────────────────────────────────────────────────────

def build_waterfall(df: pd.DataFrame) -> pd.DataFrame:
    since = df[df["is_since_launch"]]
    steps = [
        ("GMV",              since["gmv"].sum()),
        ("- Discounts",     -since["discount"].sum()),
        ("- Refunds",       -since["refund_abs"].sum()),
        ("= Net GMV",        since["net_gmv"].sum()),
        ("Net Revenue",      since["net_revenue"].sum()),
        ("- Rider Cost",    -since["rider_cost"].sum()),
        ("- Packaging",     -since["packaging_cost"].sum()),
        ("- Night Store",   -since["night_store_cost_per_order"].sum()),
        ("= Contribution Margin", since["contribution_margin"].sum()),
    ]
    wf = pd.DataFrame(steps, columns=["step", "value"])
    wf["value"] = wf["value"].round(0)
    return wf


# ── Step 7: Sensitivity analysis ─────────────────────────────────────────────

def sensitivity_night_store_cost(
    df: pd.DataFrame,
    grid: pd.DataFrame,
    cost_sheet: dict,
    cost_rider: pd.Series,
    volume_multipliers: list[float] = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
) -> pd.DataFrame:
    """
    Recompute night CM under different volume assumptions.
    Holds all other variables constant; only changes orders_per_store_night.
    """
    gm_rate = cost_sheet["gross_margin_on_goods"]
    pkg     = cost_sheet["packaging_cost_per_order"]
    cpsn    = cost_sheet["night_store_cost_per_store_per_night_inr"]

    night_since = df[df["is_night"] & df["is_since_launch"]].copy()
    night_since["hour"] = night_since["created_at_ist"].dt.hour

    base_orders = len(night_since)
    base_net_rev = (gm_rate * (night_since["gmv"] - night_since["discount"] - night_since["refund_abs"])
                    + night_since["delivery_fee"]).sum()
    base_rider   = night_since["hour"].map(cost_rider).sum()
    base_pkg     = pkg * base_orders
    total_store_cost = grid["total_store_cost"].sum()  # fixed regardless of volume

    rows = []
    for mult in volume_multipliers:
        adj_orders   = base_orders * mult
        adj_net_rev  = base_net_rev * mult
        adj_rider    = base_rider * mult
        adj_pkg      = base_pkg * mult
        # store cost is FIXED — does not scale with volume
        adj_cm       = adj_net_rev - adj_rider - adj_pkg - total_store_cost
        rows.append({
            "volume_multiplier":       mult,
            "night_orders":            round(adj_orders),
            "total_net_revenue":       round(adj_net_rev, 0),
            "total_rider_cost":        round(adj_rider, 0),
            "total_packaging_cost":    round(adj_pkg, 0),
            "total_night_store_cost":  round(total_store_cost, 0),
            "total_contribution_margin": round(adj_cm, 0),
            "cm_per_order":            round(adj_cm / adj_orders, 2) if adj_orders > 0 else None,
        })
    return pd.DataFrame(rows)


# ── Step 8: Break-even analysis ───────────────────────────────────────────────

def break_even_analysis(
    df: pd.DataFrame,
    grid: pd.DataFrame,
    cost_sheet: dict,
    cost_rider: pd.Series,
) -> dict:
    """
    Break-even: how many night orders per store-night are needed for CM = 0?
    Uses average per-order economics (net_rev, rider, packaging) from actual data.
    Night store cost is fixed at 2300/store-night.
    """
    gm_rate = cost_sheet["gross_margin_on_goods"]
    pkg     = cost_sheet["packaging_cost_per_order"]
    cpsn    = cost_sheet["night_store_cost_per_store_per_night_inr"]

    night_since = df[df["is_night"] & df["is_since_launch"]].copy()
    night_since["hour"] = night_since["created_at_ist"].dt.hour

    avg_net_rev_per_order = (
        gm_rate * (night_since["gmv"] - night_since["discount"] - night_since["refund_abs"])
        + night_since["delivery_fee"]
    ).mean()

    avg_rider_per_order   = night_since["hour"].map(cost_rider).mean()
    avg_variable_cost     = avg_rider_per_order + pkg
    avg_contribution_before_store = avg_net_rev_per_order - avg_variable_cost

    # Break-even: N * (net_rev - rider - pkg) = 2300
    # N = 2300 / (net_rev - rider - pkg)
    if avg_contribution_before_store > 0:
        breakeven_orders = cpsn / avg_contribution_before_store
    else:
        breakeven_orders = float("inf")

    actual_avg = grid[grid["night_orders"] > 0]["night_orders"].mean()

    return {
        "avg_net_revenue_per_night_order":          round(avg_net_rev_per_order, 2),
        "avg_rider_cost_per_night_order":           round(avg_rider_per_order, 2),
        "avg_packaging_per_night_order":            pkg,
        "avg_contribution_before_store_cost":       round(avg_contribution_before_store, 2),
        "night_store_cost_per_store_night":         cpsn,
        "breakeven_orders_per_store_night":         round(breakeven_orders, 1),
        "actual_avg_orders_per_store_night":        round(actual_avg, 1),
        "breakeven_gap":                            round(actual_avg - breakeven_orders, 1),
        "breakeven_met":                            actual_avg >= breakeven_orders,
    }


# ── Master runner ─────────────────────────────────────────────────────────────

def run_unit_economics(
    orders: pd.DataFrame,
    refunds: pd.DataFrame,
    stores: pd.DataFrame,
) -> dict:
    cost_sheet, cost_rider = load_cost_params()

    # Build store-night grid (includes zero-order nights)
    grid = build_store_night_grid(orders, stores, cost_sheet["night_store_cost_per_store_per_night_inr"])

    # Attach refunds and night store costs
    orders = attach_refunds(orders, refunds)
    orders = attach_night_store_cost(orders, grid)

    # Calculate all unit economics
    orders = calculate_unit_economics(orders, cost_sheet, cost_rider)

    # Summaries
    summary_period  = summarise(orders, ["period"])
    summary_city    = summarise(orders, ["city", "period"])
    summary_hour    = summarise(orders, ["hour_band"])
    summary_store   = summarise(orders, ["store_id", "city"])
    summary_week    = summarise(
        orders.assign(week_start=orders["created_at_ist"].dt.to_period("W").dt.start_time),
        ["week_start", "period"],
    )
    summary_overall = summarise(orders, ["period"])

    waterfall   = build_waterfall(orders)
    sensitivity = sensitivity_night_store_cost(orders, grid, cost_sheet, cost_rider)
    breakeven   = break_even_analysis(orders, grid, cost_sheet, cost_rider)

    return {
        "orders":           orders,
        "grid":             grid,
        "summary_period":   summary_period,
        "summary_city":     summary_city,
        "summary_hour":     summary_hour,
        "summary_store":    summary_store,
        "summary_week":     summary_week,
        "waterfall":        waterfall,
        "sensitivity":      sensitivity,
        "breakeven":        breakeven,
        "cost_sheet":       cost_sheet,
    }
