"""
src/profitability_opportunities.py
===================================
Bonus 3: Night Profitability Opportunity Map

Identifies where night operations are most/least profitable and quantifies
the specific levers available to improve contribution margin.

OUTPUTS
-------
- b3_city_opportunity.csv        : city-level night CM, rank, gap to break-even
- b3_hour_opportunity.csv        : hour-level CM and rider cost breakdown
- b3_store_opportunity.csv       : store-level night CM with break-even orders needed
- b3_unprofitable_store_nights.csv : store-nights below CM=0 threshold
- b3_rider_optimisation.csv      : rider cost savings from hour-shifting scenarios
- b3_selective_free_delivery.csv : which customer segments benefit from free delivery
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

from src.config import OUTPUTS_DIR, logger

LAUNCH = pd.Timestamp("2026-09-28")
NIGHT_STORE_COST = 2300.0
PACKAGING        = 7.0
GM_RATE          = 0.22


# ── 1. City opportunity map ───────────────────────────────────────────────────

def city_opportunity(oe: pd.DataFrame) -> pd.DataFrame:
    """
    Rank cities by night CM per order. Quantify gap to break-even.
    Break-even per city = orders needed so that total CM >= 0.
    """
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()

    city = night.groupby("city").agg(
        night_orders      = ("order_id",                  "count"),
        total_cm          = ("contribution_margin",        "sum"),
        avg_cm            = ("contribution_margin",        "mean"),
        avg_net_rev       = ("net_revenue",                "mean"),
        avg_rider         = ("rider_cost",                 "mean"),
        total_store_cost  = ("night_store_cost_per_order", "sum"),
        avg_gmv           = ("gmv",                        "mean"),
        refund_rate       = ("refund_abs",                 lambda x: (x > 0).mean() * 100),
    ).round(2).reset_index()

    city["cm_rank"]          = city["avg_cm"].rank(ascending=False).astype(int)
    city["total_loss"]       = city["total_cm"].clip(upper=0).abs().round(0)
    city["orders_to_breakeven"] = np.where(
        city["avg_cm"] < 0,
        # Additional orders needed: |total_cm| / avg_cm_before_store_cost
        (city["total_store_cost"] / (city["avg_net_rev"] - city["avg_rider"] - PACKAGING)).round(0),
        0,
    )
    city = city.sort_values("cm_rank")
    return city


# ── 2. Hour opportunity map ───────────────────────────────────────────────────

def hour_opportunity(oe: pd.DataFrame) -> pd.DataFrame:
    """
    CM breakdown by hour (0–3 only for night window).
    Identifies which hours are least/most profitable and rider cost contribution.
    """
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    night["hour"] = night["created_at_ist"].dt.hour

    hour = night.groupby("hour").agg(
        orders          = ("order_id",                  "count"),
        avg_cm          = ("contribution_margin",        "mean"),
        avg_net_rev     = ("net_revenue",                "mean"),
        avg_rider       = ("rider_cost",                 "mean"),
        avg_store_cost  = ("night_store_cost_per_order", "mean"),
        avg_gmv         = ("gmv",                        "mean"),
        total_cm        = ("contribution_margin",        "sum"),
    ).round(2).reset_index()

    hour["rider_pct_of_net_rev"] = (hour["avg_rider"] / hour["avg_net_rev"] * 100).round(1)
    hour["store_pct_of_net_rev"] = (hour["avg_store_cost"] / hour["avg_net_rev"] * 100).round(1)
    hour["order_share_pct"]      = (hour["orders"] / hour["orders"].sum() * 100).round(1)

    return hour.sort_values("hour")


# ── 3. Store opportunity map ──────────────────────────────────────────────────

def store_opportunity(oe: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    """
    Store-level night CM. For unprofitable stores, compute orders needed to break even.
    """
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()

    store = night.groupby(["store_id", "city"]).agg(
        night_orders     = ("order_id",                  "count"),
        total_cm         = ("contribution_margin",        "sum"),
        avg_cm           = ("contribution_margin",        "mean"),
        avg_net_rev      = ("net_revenue",                "mean"),
        avg_rider        = ("rider_cost",                 "mean"),
        total_store_cost = ("night_store_cost_per_order", "sum"),
        avg_gmv          = ("gmv",                        "mean"),
    ).round(2).reset_index()

    # Nights operated per store
    nights_per_store = grid.groupby("store_id")["night_date"].count().reset_index(name="nights_operated")
    store = store.merge(nights_per_store, on="store_id", how="left")
    store["avg_orders_per_night"] = (store["night_orders"] / store["nights_operated"]).round(1)

    # Break-even orders per night
    store["cm_before_store"] = store["avg_net_rev"] - store["avg_rider"] - PACKAGING
    store["breakeven_orders_per_night"] = np.where(
        store["cm_before_store"] > 0,
        (NIGHT_STORE_COST / store["cm_before_store"]).round(1),
        np.inf,
    )
    store["breakeven_gap"] = (store["avg_orders_per_night"] - store["breakeven_orders_per_night"]).round(1)
    store["is_profitable"] = store["total_cm"] > 0
    store["cm_rank"]       = store["avg_cm"].rank(ascending=False).astype(int)

    return store.sort_values("avg_cm", ascending=False)


# ── 4. Unprofitable store-nights ──────────────────────────────────────────────

def unprofitable_store_nights(oe: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    """
    Identify individual store-nights where allocated CM < 0.
    These are candidates for operational review or closure.
    """
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    night["night_date"] = night["created_at_ist"].dt.date

    sn = night.groupby(["store_id", "night_date"]).agg(
        orders   = ("order_id",            "count"),
        total_cm = ("contribution_margin", "sum"),
        avg_cm   = ("contribution_margin", "mean"),
    ).reset_index()

    sn = sn.merge(grid[["store_id","night_date","cost_per_order"]], on=["store_id","night_date"], how="left")
    sn["is_unprofitable"] = sn["total_cm"] < 0
    unprofitable = sn[sn["is_unprofitable"]].copy()
    unprofitable["loss"] = unprofitable["total_cm"].abs().round(2)

    logger.info("Unprofitable store-nights: %d of %d (%.1f%%)",
                len(unprofitable), len(sn), len(unprofitable)/len(sn)*100)
    return unprofitable.sort_values("total_cm")


# ── 5. Rider cost optimisation ────────────────────────────────────────────────

def rider_optimisation(oe: pd.DataFrame) -> pd.DataFrame:
    """
    Quantify potential savings from shifting orders to lower-cost hours.
    Night hours 0-3 all cost ₹58/order. Shoulder hours 4-5 cost ₹42/order.
    Scenario: if X% of hour-0 orders shifted to hour-4 (post-window), what is the saving?

    This is a hypothetical scenario — actual demand shifting is not guaranteed.
    """
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    night["hour"] = night["created_at_ist"].dt.hour

    hour_counts = night.groupby("hour")["order_id"].count()
    current_rider_cost = night["rider_cost"].sum()

    rows = []
    for shift_pct in [0.05, 0.10, 0.20, 0.30]:
        # Shift `shift_pct` of hour-0 orders to hour-4 (₹42 instead of ₹58)
        h0_orders = hour_counts.get(0, 0)
        shifted   = h0_orders * shift_pct
        saving    = shifted * (58 - 42)  # ₹16 saving per shifted order
        new_cost  = current_rider_cost - saving
        rows.append({
            "scenario":                  f"Shift {shift_pct:.0%} of 00:00 orders to 04:00",
            "orders_shifted":            round(shifted),
            "rider_cost_saving_inr":     round(saving, 0),
            "new_total_rider_cost_inr":  round(new_cost, 0),
            "saving_pct":                round(saving / current_rider_cost * 100, 2),
        })

    # Also: what if we reduced night window to 01:00-03:59 (drop hour 0)?
    h0_cm = night[night["hour"] == 0]["contribution_margin"].sum()
    h0_orders_total = hour_counts.get(0, 0)
    rows.append({
        "scenario":                  "Close 00:00 hour entirely",
        "orders_shifted":            int(h0_orders_total),
        "rider_cost_saving_inr":     round(night[night["hour"]==0]["rider_cost"].sum(), 0),
        "new_total_rider_cost_inr":  round(current_rider_cost - night[night["hour"]==0]["rider_cost"].sum(), 0),
        "saving_pct":                round(night[night["hour"]==0]["rider_cost"].sum() / current_rider_cost * 100, 2),
    })

    return pd.DataFrame(rows)


# ── 6. Selective free delivery opportunity ────────────────────────────────────

def selective_free_delivery(oe: pd.DataFrame, experiment: pd.DataFrame) -> pd.DataFrame:
    """
    Identify which customer segments would benefit most from targeted free delivery.
    Segments: high-value repeat customers, new customers, city-specific.
    Uses actual CM data — no fabricated uplift assumptions.
    """
    since = oe[oe["is_since_launch"]].copy()
    night = since[since["is_night"]].copy()

    # Merge experiment group
    night = night.merge(experiment[["customer_id","experiment_group"]], on="customer_id", how="left")

    # Customer value tier based on total GMV
    cust_gmv = since.groupby("customer_id")["gmv"].sum()
    quantiles = cust_gmv.quantile([0.33, 0.67])
    def value_tier(gmv):
        if gmv <= quantiles[0.33]: return "Low Value"
        if gmv <= quantiles[0.67]: return "Mid Value"
        return "High Value"
    since["value_tier"] = since["customer_id"].map(cust_gmv).apply(value_tier)
    night = night.merge(since[["order_id","value_tier"]].drop_duplicates(), on="order_id", how="left")

    seg = night.groupby(["value_tier","experiment_group"]).agg(
        orders    = ("order_id",            "count"),
        avg_cm    = ("contribution_margin", "mean"),
        avg_gmv   = ("gmv",                 "mean"),
        avg_fee   = ("delivery_fee",        "mean"),
    ).round(2).reset_index()

    # Pivot to compare free vs control within each segment
    pivot = seg.pivot_table(
        index="value_tier",
        columns="experiment_group",
        values=["avg_cm","avg_gmv","avg_fee","orders"],
        aggfunc="first",
    )
    pivot.columns = [f"{col[0]}_{col[1]}" for col in pivot.columns]
    pivot = pivot.reset_index()

    if "avg_cm_free_delivery" in pivot.columns and "avg_cm_control" in pivot.columns:
        pivot["cm_diff"] = (pivot["avg_cm_free_delivery"] - pivot["avg_cm_control"]).round(2)
        pivot["free_delivery_beneficial"] = pivot["cm_diff"] > 0

    return pivot


# ── Master runner ─────────────────────────────────────────────────────────────

def run_profitability_opportunities(oe: pd.DataFrame, grid: pd.DataFrame,
                                    experiment: pd.DataFrame) -> dict:
    logger.info("Running profitability opportunity map (Bonus 3)...")

    city_opp    = city_opportunity(oe)
    hour_opp    = hour_opportunity(oe)
    store_opp   = store_opportunity(oe, grid)
    unprof_sn   = unprofitable_store_nights(oe, grid)
    rider_opt   = rider_optimisation(oe)
    sel_free    = selective_free_delivery(oe, experiment)

    city_opp.to_csv(OUTPUTS_DIR  / "b3_city_opportunity.csv",           index=False)
    hour_opp.to_csv(OUTPUTS_DIR  / "b3_hour_opportunity.csv",           index=False)
    store_opp.to_csv(OUTPUTS_DIR / "b3_store_opportunity.csv",          index=False)
    unprof_sn.to_csv(OUTPUTS_DIR / "b3_unprofitable_store_nights.csv",  index=False)
    rider_opt.to_csv(OUTPUTS_DIR / "b3_rider_optimisation.csv",         index=False)
    sel_free.to_csv(OUTPUTS_DIR  / "b3_selective_free_delivery.csv",    index=False)

    logger.info("Bonus 3 outputs saved to outputs/")

    return {
        "city_opportunity":    city_opp,
        "hour_opportunity":    hour_opp,
        "store_opportunity":   store_opp,
        "unprofitable_sn":     unprof_sn,
        "rider_optimisation":  rider_opt,
        "selective_free":      sel_free,
    }
