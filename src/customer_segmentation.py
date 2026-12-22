"""
src/customer_segmentation.py
=============================
Bonus 4: Customer Segmentation

APPROACH
--------
RFM (Recency, Frequency, Monetary) segmentation extended with:
  - N: Night purchase behaviour (night order share)
  - R: Repeat behaviour flag

Scoring: each dimension scored 1-4 using quartile binning.
Segments defined by RFM score combinations, then enriched with night behaviour.

SEGMENTS DEFINED
----------------
Champions        : R=4, F=4, M=4  — best customers, high value, recent
Loyal            : F>=3, M>=3      — frequent and valuable
At Risk          : R<=2, F>=3      — were frequent, now lapsing
New Promising    : R=4, F=1        — just joined, high recency
Low Value        : F=1, M=1        — infrequent, low spend
Night Champions  : Champions + night_user
Night Explorers  : night_user, not Champion/Loyal

OUTPUTS
-------
- b4_customer_segments.csv        : one row per customer with segment label
- b4_segment_summary.csv          : segment-level KPIs
- b4_segment_strategies.csv       : actionable strategy per segment
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

from src.config import OUTPUTS_DIR, RANDOM_SEED, logger

LAUNCH = pd.Timestamp("2026-09-28")
RNG    = np.random.default_rng(RANDOM_SEED)


# ── 1. Build RFM table ────────────────────────────────────────────────────────

def build_rfm(oe: pd.DataFrame) -> pd.DataFrame:
    """
    Compute RFM metrics for each customer using since-launch orders.
    Reference date = day after last observed order.
    """
    since = oe[oe["is_since_launch"]].copy()
    ref_date = since["created_at_ist"].max() + pd.Timedelta(days=1)

    rfm = since.groupby("customer_id").agg(
        last_order_date  = ("created_at_ist",        "max"),
        frequency        = ("order_id",              "count"),
        monetary         = ("gmv",                   "sum"),
        total_cm         = ("contribution_margin",   "sum"),
        avg_order_value  = ("gmv",                   "mean"),
        night_orders     = ("is_night",              "sum"),
        total_orders     = ("order_id",              "count"),
        cities_ordered   = ("city",                  "nunique"),
    ).reset_index()

    rfm["recency_days"]   = (ref_date - rfm["last_order_date"]).dt.days
    rfm["night_share"]    = (rfm["night_orders"] / rfm["total_orders"]).round(3)
    rfm["is_night_user"]  = rfm["night_orders"] > 0
    rfm["is_repeat"]      = rfm["frequency"] >= 2

    return rfm


# ── 2. Score RFM ──────────────────────────────────────────────────────────────

def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    """
    Score each dimension 1-4 using quartile binning.
    Recency: lower days = better = higher score (inverted).
    Frequency, Monetary: higher = better = higher score.
    """
    df = rfm.copy()

    # Recency: invert so recent = 4
    df["r_score"] = pd.qcut(df["recency_days"], q=4, labels=[4,3,2,1], duplicates="drop").astype(int)
    df["f_score"] = pd.qcut(df["frequency"],    q=4, labels=[1,2,3,4], duplicates="drop").astype(int)
    df["m_score"] = pd.qcut(df["monetary"],     q=4, labels=[1,2,3,4], duplicates="drop").astype(int)

    df["rfm_score"] = df["r_score"].astype(str) + df["f_score"].astype(str) + df["m_score"].astype(str)
    df["rfm_total"] = df["r_score"] + df["f_score"] + df["m_score"]

    return df


# ── 3. Assign segments ────────────────────────────────────────────────────────

def assign_segments(rfm_scored: pd.DataFrame) -> pd.DataFrame:
    """
    Rule-based segment assignment from RFM scores + night behaviour.
    Rules applied in priority order (first match wins).
    """
    df = rfm_scored.copy()

    def segment(row):
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        night   = row["is_night_user"]
        total   = row["rfm_total"]

        if r == 4 and f == 4 and m == 4 and night:
            return "Night Champions"
        if r == 4 and f == 4 and m == 4:
            return "Champions"
        if f >= 3 and m >= 3 and night:
            return "Night Loyalists"
        if f >= 3 and m >= 3:
            return "Loyal Customers"
        if r >= 3 and f == 1 and m <= 2:
            return "New Customers"
        if r <= 2 and f >= 3:
            return "At Risk"
        if r == 1 and f >= 2:
            return "Lost"
        if night and total >= 7:
            return "Night Explorers"
        if total >= 9:
            return "Potential Loyalists"
        if m >= 3 and f <= 2:
            return "Big Spenders"
        return "Low Engagement"

    df["segment"] = df.apply(segment, axis=1)
    return df


# ── 4. Segment summary ────────────────────────────────────────────────────────

def segment_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate KPIs per segment."""
    summary = df.groupby("segment").agg(
        n_customers      = ("customer_id",     "count"),
        avg_recency_days = ("recency_days",     "mean"),
        avg_frequency    = ("frequency",        "mean"),
        avg_monetary     = ("monetary",         "mean"),
        avg_cm           = ("total_cm",         "mean"),
        avg_night_share  = ("night_share",      "mean"),
        pct_night_users  = ("is_night_user",    "mean"),
        pct_repeat       = ("is_repeat",        "mean"),
        total_gmv        = ("monetary",         "sum"),
        total_cm         = ("total_cm",         "sum"),
    ).round(2).reset_index()

    summary["pct_night_users"] = (summary["pct_night_users"] * 100).round(1)
    summary["pct_repeat"]      = (summary["pct_repeat"]      * 100).round(1)
    summary["gmv_share_pct"]   = (summary["total_gmv"] / summary["total_gmv"].sum() * 100).round(1)
    summary["cm_share_pct"]    = (summary["total_cm"]  / summary["total_cm"].sum()  * 100).round(1)
    summary = summary.sort_values("total_cm", ascending=False)

    return summary


# ── 5. Actionable strategies ──────────────────────────────────────────────────

STRATEGIES = {
    "Night Champions": {
        "priority":    "Protect",
        "strategy":    "VIP programme with exclusive night perks (early access, priority delivery). "
                       "Personalised thank-you communications. Referral incentives.",
        "kpi_target":  "Maintain frequency >= current level. Churn rate < 5%.",
        "night_angle": "Offer loyalty points multiplier on night orders to reinforce behaviour.",
    },
    "Champions": {
        "priority":    "Grow",
        "strategy":    "Introduce to night ordering via targeted push notifications at 23:30. "
                       "First night order discount (time-limited, not permanent).",
        "kpi_target":  "Convert 20% to night users within 4 weeks.",
        "night_angle": "Night trial offer: ₹10 off first night order (cheaper than free delivery).",
    },
    "Night Loyalists": {
        "priority":    "Retain",
        "strategy":    "Subscription model for night delivery (flat monthly fee). "
                       "Cross-sell daytime categories they haven't tried.",
        "kpi_target":  "Increase daytime order frequency by 10%.",
        "night_angle": "Night subscription at ₹99/month covers delivery fee — profitable at 4+ orders/month.",
    },
    "Loyal Customers": {
        "priority":    "Upsell",
        "strategy":    "Night ordering education campaign. Show night-exclusive products. "
                       "Gamification: 'Night Owl' badge after first night order.",
        "kpi_target":  "15% night conversion rate within 6 weeks.",
        "night_angle": "Highlight convenience angle — groceries ready when you wake up.",
    },
    "New Customers": {
        "priority":    "Activate",
        "strategy":    "Onboarding sequence: second-order incentive within 7 days. "
                       "Category discovery prompts. Do NOT offer free delivery — too early.",
        "kpi_target":  "Second order within 14 days for 40% of cohort.",
        "night_angle": "Introduce night ordering only after 3rd order — avoid overwhelming new users.",
    },
    "At Risk": {
        "priority":    "Win Back",
        "strategy":    "Re-engagement campaign: 'We miss you' with ₹30 off next order. "
                       "Survey to understand churn reason. Time-limited offer (48 hours).",
        "kpi_target":  "Reactivate 25% within 2 weeks of campaign.",
        "night_angle": "If previously a night user, highlight new night products/improvements.",
    },
    "Lost": {
        "priority":    "Reactivate",
        "strategy":    "Low-cost reactivation: push notification only (no discount). "
                       "If no response in 30 days, suppress from marketing to reduce cost.",
        "kpi_target":  "5% reactivation rate acceptable. Focus budget elsewhere.",
        "night_angle": "Not a priority for night-specific campaigns.",
    },
    "Night Explorers": {
        "priority":    "Develop",
        "strategy":    "Increase night order frequency via personalised product recommendations. "
                       "Show 'customers like you also ordered' at night.",
        "kpi_target":  "Double night order frequency within 8 weeks.",
        "night_angle": "Night-specific push at 23:00 with personalised basket suggestion.",
    },
    "Potential Loyalists": {
        "priority":    "Nurture",
        "strategy":    "Loyalty programme enrolment. Category expansion prompts. "
                       "Introduce subscription tier.",
        "kpi_target":  "Move 30% to Loyal segment within 8 weeks.",
        "night_angle": "Night ordering as a differentiator — 'only Zippto delivers at midnight'.",
    },
    "Big Spenders": {
        "priority":    "Retain",
        "strategy":    "High-value basket customers who order infrequently. "
                       "Subscription with free delivery to increase frequency.",
        "kpi_target":  "Increase order frequency from ~1.5 to 2.5/month.",
        "night_angle": "Premium night delivery tier (guaranteed 30-min window) at ₹49.",
    },
    "Low Engagement": {
        "priority":    "Minimise Cost",
        "strategy":    "Suppress from paid campaigns. Email-only re-engagement. "
                       "Do not offer discounts — margin negative at this frequency.",
        "kpi_target":  "Reduce marketing spend on this segment by 80%.",
        "night_angle": "No night-specific investment warranted.",
    },
}

def build_strategy_table() -> pd.DataFrame:
    rows = []
    for segment, s in STRATEGIES.items():
        rows.append({
            "segment":      segment,
            "priority":     s["priority"],
            "strategy":     s["strategy"],
            "kpi_target":   s["kpi_target"],
            "night_angle":  s["night_angle"],
        })
    return pd.DataFrame(rows)


# ── Master runner ─────────────────────────────────────────────────────────────

def run_customer_segmentation(oe: pd.DataFrame) -> dict:
    logger.info("Running customer segmentation (Bonus 4)...")

    rfm        = build_rfm(oe)
    rfm_scored = score_rfm(rfm)
    segmented  = assign_segments(rfm_scored)
    summary    = segment_summary(segmented)
    strategies = build_strategy_table()

    segmented.to_csv(OUTPUTS_DIR  / "b4_customer_segments.csv",   index=False)
    summary.to_csv(OUTPUTS_DIR    / "b4_segment_summary.csv",     index=False)
    strategies.to_csv(OUTPUTS_DIR / "b4_segment_strategies.csv",  index=False)

    logger.info("Segments: %s", segmented["segment"].value_counts().to_dict())
    logger.info("Bonus 4 outputs saved to outputs/")

    return {
        "rfm":        rfm_scored,
        "segmented":  segmented,
        "summary":    summary,
        "strategies": strategies,
    }
