"""
src/customer_analysis.py
========================
Bonus 1: Daytime Behaviour of Night Users

METHODOLOGY NOTES
-----------------
Selection bias risk: night users self-select into night ordering. A raw comparison
of night-users vs non-night-users conflates engagement level with night behaviour.

Mitigations applied:
1. Pre/post comparison within the same customers (before vs after launch).
   Customers who later become night users are compared to themselves pre-launch.
2. Matched comparison: non-night users are matched on pre-launch order frequency
   to control for baseline engagement differences.
3. All causal language is avoided; findings are described as associations.

OUTPUTS
-------
- daytime_behaviour_summary.csv   : pre/post day-order stats by user type
- cohort_retention.csv            : weekly retention by first-order cohort
- customer_value_over_time.csv    : cumulative GMV/CM by week since first order
- night_user_profile.csv          : segment-level profile comparison
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

from src.config import OUTPUTS_DIR, RANDOM_SEED, logger

LAUNCH = pd.Timestamp("2026-09-28")
RNG    = np.random.default_rng(RANDOM_SEED)


# ── 1. Classify users ─────────────────────────────────────────────────────────

def classify_users(oe: pd.DataFrame) -> pd.DataFrame:
    """
    Returns one row per customer with:
      - is_night_user: placed >=1 night order since launch
      - pre_launch_day_orders: day orders before launch (baseline)
      - post_launch_day_orders: day orders since launch
      - post_launch_night_orders
      - first_order_date, last_order_date
    """
    pre  = oe[~oe["is_since_launch"]].copy()
    post = oe[oe["is_since_launch"]].copy()

    pre_agg = pre.groupby("customer_id").agg(
        pre_day_orders = ("order_id", "count"),
        pre_gmv        = ("gmv",      "sum"),
    ).reset_index()

    post_day   = post[~post["is_night"]].groupby("customer_id").agg(
        post_day_orders = ("order_id", "count"),
        post_day_gmv    = ("gmv",      "sum"),
        post_day_cm     = ("contribution_margin", "sum"),
    ).reset_index()

    post_night = post[post["is_night"]].groupby("customer_id").agg(
        post_night_orders = ("order_id", "count"),
        post_night_gmv    = ("gmv",      "sum"),
        post_night_cm     = ("contribution_margin", "sum"),
    ).reset_index()

    first_last = oe.groupby("customer_id")["created_at_ist"].agg(["min","max"]).reset_index()
    first_last.columns = ["customer_id", "first_order_date", "last_order_date"]

    df = first_last.copy()
    df = df.merge(pre_agg,    on="customer_id", how="left")
    df = df.merge(post_day,   on="customer_id", how="left")
    df = df.merge(post_night, on="customer_id", how="left")

    for col in ["pre_day_orders","pre_gmv","post_day_orders","post_day_gmv",
                "post_day_cm","post_night_orders","post_night_gmv","post_night_cm"]:
        df[col] = df[col].fillna(0.0)

    df["is_night_user"] = df["post_night_orders"] > 0
    df["total_post_orders"] = df["post_day_orders"] + df["post_night_orders"]

    logger.info("User classification: %d night users, %d day-only users",
                df["is_night_user"].sum(), (~df["is_night_user"]).sum())
    return df


# ── 2. Pre/post comparison ────────────────────────────────────────────────────

def pre_post_comparison(user_df: pd.DataFrame) -> pd.DataFrame:
    """
    For customers active both pre- and post-launch, compare their own
    daytime ordering rate before vs after launch.
    Separates night users from day-only users to show differential change.
    """
    # Only customers with pre-launch activity (avoids new-customer confound)
    active_pre = user_df[user_df["pre_day_orders"] > 0].copy()

    rows = []
    for is_night, grp in active_pre.groupby("is_night_user"):
        label = "Night User" if is_night else "Day-Only User"
        n = len(grp)
        pre_mean  = grp["pre_day_orders"].mean()
        post_mean = grp["post_day_orders"].mean()
        # Normalise to per-week rate (pre = ~8 weeks before launch, post = 8 weeks after)
        pre_rate  = pre_mean / 8.0
        post_rate = post_mean / 8.0
        change    = post_rate - pre_rate
        change_pct = (post_rate / pre_rate - 1) * 100 if pre_rate > 0 else float("nan")

        # Mann-Whitney test: are post-launch day orders different from pre-launch?
        _, p = mannwhitneyu(grp["post_day_orders"].values,
                            grp["pre_day_orders"].values,
                            alternative="two-sided")
        rows.append({
            "user_type":              label,
            "n_customers":            n,
            "pre_launch_day_orders_per_week":  round(pre_rate, 3),
            "post_launch_day_orders_per_week": round(post_rate, 3),
            "change_per_week":        round(change, 3),
            "change_pct":             round(change_pct, 1),
            "p_value_mw":             round(p, 4),
            "significant":            p < 0.05,
        })

    return pd.DataFrame(rows)


# ── 3. Matched comparison ─────────────────────────────────────────────────────

def matched_comparison(user_df: pd.DataFrame, n_bins: int = 5) -> pd.DataFrame:
    """
    Match night users to day-only users on pre-launch order frequency quintile.
    Within each quintile, compare post-launch day-order rates.
    This controls for the confound that night users may simply be more active.
    """
    active = user_df[user_df["pre_day_orders"] > 0].copy()
    active["pre_quintile"] = pd.qcut(
        active["pre_day_orders"], q=n_bins, labels=False, duplicates="drop"
    )

    rows = []
    for q, grp in active.groupby("pre_quintile"):
        night = grp[grp["is_night_user"]]
        day   = grp[~grp["is_night_user"]]
        if len(night) < 5 or len(day) < 5:
            continue

        night_post = night["post_day_orders"].mean()
        day_post   = day["post_day_orders"].mean()
        diff       = night_post - day_post
        _, p = mannwhitneyu(night["post_day_orders"].values,
                            day["post_day_orders"].values,
                            alternative="two-sided")
        rows.append({
            "pre_launch_quintile":          int(q) + 1,
            "pre_launch_orders_range":      f"{grp['pre_day_orders'].min():.0f}–{grp['pre_day_orders'].max():.0f}",
            "n_night_users":                len(night),
            "n_day_only_users":             len(day),
            "night_user_post_day_orders":   round(night_post, 2),
            "day_only_post_day_orders":     round(day_post, 2),
            "difference":                   round(diff, 2),
            "p_value_mw":                   round(p, 4),
            "significant":                  p < 0.05,
        })

    return pd.DataFrame(rows)


# ── 4. Cohort retention ───────────────────────────────────────────────────────

def cohort_retention(oe: pd.DataFrame) -> pd.DataFrame:
    """
    Weekly cohort retention: % of customers from each first-order week
    who placed an order in each subsequent week.
    """
    since = oe[oe["is_since_launch"]].copy()
    since["week"] = since["created_at_ist"].dt.to_period("W").dt.start_time

    first_week = since.groupby("customer_id")["week"].min().reset_index()
    first_week.columns = ["customer_id", "cohort_week"]
    cohort_size = first_week.groupby("cohort_week")["customer_id"].count()

    since = since.merge(first_week, on="customer_id")
    since["weeks_since"] = ((since["week"] - since["cohort_week"]).dt.days // 7).clip(lower=0)

    retention = (
        since.groupby(["cohort_week", "weeks_since"])["customer_id"]
        .nunique()
        .reset_index(name="active_customers")
    )
    retention["cohort_size"]    = retention["cohort_week"].map(cohort_size)
    retention["retention_rate"] = (retention["active_customers"] / retention["cohort_size"] * 100).round(1)
    retention["cohort_week"]    = retention["cohort_week"].astype(str)

    return retention


# ── 5. Customer value over time ───────────────────────────────────────────────

def customer_value_over_time(oe: pd.DataFrame) -> pd.DataFrame:
    """
    Cumulative GMV and CM per customer by weeks since their first order.
    Separated by night-user vs day-only-user status.
    Shows whether night users become more valuable over time.
    """
    since = oe[oe["is_since_launch"]].copy()

    night_customers = set(since[since["is_night"]]["customer_id"].unique())
    since["user_type"] = since["customer_id"].apply(
        lambda c: "Night User" if c in night_customers else "Day-Only User"
    )

    first_order = since.groupby("customer_id")["created_at_ist"].min().reset_index()
    first_order.columns = ["customer_id", "first_order_date"]
    since = since.merge(first_order, on="customer_id")
    since["days_since_first"] = (since["created_at_ist"] - since["first_order_date"]).dt.days
    since["week_since_first"] = since["days_since_first"] // 7

    weekly_value = since.groupby(["user_type", "week_since_first"]).agg(
        orders    = ("order_id",            "count"),
        total_gmv = ("gmv",                 "sum"),
        total_cm  = ("contribution_margin", "sum"),
        customers = ("customer_id",         "nunique"),
    ).reset_index()

    weekly_value["avg_gmv_per_customer"] = (weekly_value["total_gmv"] / weekly_value["customers"]).round(2)
    weekly_value["avg_cm_per_customer"]  = (weekly_value["total_cm"]  / weekly_value["customers"]).round(2)

    return weekly_value


# ── 6. Night user profile ─────────────────────────────────────────────────────

def night_user_profile(oe: pd.DataFrame, user_df: pd.DataFrame) -> pd.DataFrame:
    """
    Side-by-side profile of night users vs day-only users across key metrics.
    """
    since = oe[oe["is_since_launch"]].copy()
    night_customers = set(since[since["is_night"]]["customer_id"].unique())

    cust_agg = since.groupby("customer_id").agg(
        total_orders = ("order_id",            "count"),
        total_gmv    = ("gmv",                 "sum"),
        total_cm     = ("contribution_margin", "sum"),
        avg_gmv      = ("gmv",                 "mean"),
    ).reset_index()
    cust_agg["user_type"] = cust_agg["customer_id"].apply(
        lambda c: "Night User" if c in night_customers else "Day-Only User"
    )

    profile = cust_agg.groupby("user_type").agg(
        n_customers       = ("customer_id",   "count"),
        avg_total_orders  = ("total_orders",  "mean"),
        avg_total_gmv     = ("total_gmv",     "mean"),
        avg_total_cm      = ("total_cm",      "mean"),
        avg_order_value   = ("avg_gmv",       "mean"),
        median_orders     = ("total_orders",  "median"),
        median_gmv        = ("total_gmv",     "median"),
    ).round(2).reset_index()

    return profile


# ── Master runner ─────────────────────────────────────────────────────────────

def run_customer_analysis(oe: pd.DataFrame) -> dict:
    logger.info("Running customer analysis (Bonus 1)...")

    user_df    = classify_users(oe)
    pre_post   = pre_post_comparison(user_df)
    matched    = matched_comparison(user_df)
    retention  = cohort_retention(oe)
    value_time = customer_value_over_time(oe)
    profile    = night_user_profile(oe, user_df)

    # Save outputs
    pre_post.to_csv(OUTPUTS_DIR / "b1_daytime_behaviour_pre_post.csv",   index=False)
    matched.to_csv(OUTPUTS_DIR  / "b1_daytime_behaviour_matched.csv",    index=False)
    retention.to_csv(OUTPUTS_DIR / "b1_cohort_retention.csv",            index=False)
    value_time.to_csv(OUTPUTS_DIR / "b1_customer_value_over_time.csv",   index=False)
    profile.to_csv(OUTPUTS_DIR   / "b1_night_user_profile.csv",          index=False)

    logger.info("Bonus 1 outputs saved to outputs/")

    return {
        "user_df":    user_df,
        "pre_post":   pre_post,
        "matched":    matched,
        "retention":  retention,
        "value_time": value_time,
        "profile":    profile,
    }
