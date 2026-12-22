"""
dashboard/pages/p10_segmentation.py  —  Bonus 4: Customer Segmentation (RFM+N)
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    NIGHT_COL, DAY_COL, POS_COL, NEG_COL, CITY_PALETTE, def_box,
)
from dashboard.data import apply_filters

LAUNCH = pd.Timestamp("2026-09-28")

SEGMENT_COLORS = {
    "Night Champions":    "#6366f1",
    "Champions":          "#8b5cf6",
    "Night Loyalists":    "#06b6d4",
    "Loyal Customers":    "#10b981",
    "New Customers":      "#f59e0b",
    "At Risk":            "#ef4444",
    "Lost":               "#dc2626",
    "Night Explorers":    "#a78bfa",
    "Potential Loyalists":"#34d399",
    "Big Spenders":       "#fbbf24",
    "Low Engagement":     "#64748b",
}

STRATEGIES = {
    "Night Champions":    ("Protect",       "VIP programme with exclusive night perks. Referral incentives. Loyalty points multiplier on night orders."),
    "Champions":          ("Grow",          "Introduce to night ordering via push at 23:30. First night order discount (time-limited, not permanent)."),
    "Night Loyalists":    ("Retain",        "Night subscription model (₹99/month). Cross-sell daytime categories."),
    "Loyal Customers":    ("Upsell",        "Night ordering education campaign. 'Night Owl' badge gamification."),
    "New Customers":      ("Activate",      "Second-order incentive within 7 days. Do NOT offer free delivery yet."),
    "At Risk":            ("Win Back",      "'We miss you' with ₹30 off next order. Time-limited 48-hour offer."),
    "Lost":               ("Reactivate",    "Push notification only. Suppress from paid campaigns after 30 days."),
    "Night Explorers":    ("Develop",       "Personalised night product recommendations. Night-specific push at 23:00."),
    "Potential Loyalists":("Nurture",       "Loyalty programme enrolment. Subscription tier introduction."),
    "Big Spenders":       ("Retain",        "Subscription with free delivery to increase frequency."),
    "Low Engagement":     ("Minimise Cost", "Email-only. No discounts. Reduce marketing spend by 80%."),
}


def _build_rfm(since: pd.DataFrame) -> pd.DataFrame:
    ref_date = since["created_at_ist"].max() + pd.Timedelta(days=1)
    rfm = since.groupby("customer_id").agg(
        last_order_date = ("created_at_ist",        "max"),
        frequency       = ("order_id",              "count"),
        monetary        = ("gmv",                   "sum"),
        total_cm        = ("contribution_margin",   "sum"),
        night_orders    = ("is_night",              "sum"),
        total_orders    = ("order_id",              "count"),
    ).reset_index()
    rfm["recency_days"] = (ref_date - rfm["last_order_date"]).dt.days
    rfm["night_share"]  = (rfm["night_orders"] / rfm["total_orders"]).round(3)
    rfm["is_night_user"]= rfm["night_orders"] > 0
    rfm["is_repeat"]    = rfm["frequency"] >= 2
    return rfm


def _score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    df = rfm.copy()
    df["r_score"] = pd.qcut(df["recency_days"], q=4, labels=[4,3,2,1], duplicates="drop").astype(int)
    df["f_score"] = pd.qcut(df["frequency"],    q=4, labels=[1,2,3,4], duplicates="drop").astype(int)
    df["m_score"] = pd.qcut(df["monetary"],     q=4, labels=[1,2,3,4], duplicates="drop").astype(int)
    df["rfm_total"] = df["r_score"] + df["f_score"] + df["m_score"]
    return df


def _assign_segment(row) -> str:
    r, f, m, night, total = row["r_score"], row["f_score"], row["m_score"], row["is_night_user"], row["rfm_total"]
    if r == 4 and f == 4 and m == 4 and night: return "Night Champions"
    if r == 4 and f == 4 and m == 4:           return "Champions"
    if f >= 3 and m >= 3 and night:             return "Night Loyalists"
    if f >= 3 and m >= 3:                       return "Loyal Customers"
    if r >= 3 and f == 1 and m <= 2:            return "New Customers"
    if r <= 2 and f >= 3:                       return "At Risk"
    if r == 1 and f >= 2:                       return "Lost"
    if night and total >= 7:                    return "Night Explorers"
    if total >= 9:                              return "Potential Loyalists"
    if m >= 3 and f <= 2:                       return "Big Spenders"
    return "Low Engagement"


def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)
    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    since = oe[oe["is_since_launch"]].copy()
    if since.empty:
        st.info("No since-launch orders in selection.")
        return

    st.markdown("### Bonus 4: Customer Segmentation (RFM + Night Behaviour)")
    def_box(
        "Customers segmented on Recency, Frequency, Monetary value, and Night purchase behaviour. "
        "Each dimension scored 1–4 via quartile binning. "
        "Segments assigned by priority-ordered rules. Actionable strategies provided per segment."
    )

    rfm      = _build_rfm(since)
    scored   = _score_rfm(rfm)
    scored["segment"] = scored.apply(_assign_segment, axis=1)

    summary = scored.groupby("segment").agg(
        n_customers      = ("customer_id",   "count"),
        avg_recency      = ("recency_days",  "mean"),
        avg_frequency    = ("frequency",     "mean"),
        avg_monetary     = ("monetary",      "mean"),
        avg_cm           = ("total_cm",      "mean"),
        avg_night_share  = ("night_share",   "mean"),
        pct_night        = ("is_night_user", "mean"),
        pct_repeat       = ("is_repeat",     "mean"),
        total_gmv        = ("monetary",      "sum"),
        total_cm         = ("total_cm",      "sum"),
    ).round(2).reset_index()
    summary["pct_night"]  = (summary["pct_night"]  * 100).round(1)
    summary["pct_repeat"] = (summary["pct_repeat"] * 100).round(1)
    summary["gmv_share"]  = (summary["total_gmv"] / summary["total_gmv"].sum() * 100).round(1)
    summary["cm_share"]   = (summary["total_cm"]  / summary["total_cm"].sum()  * 100).round(1)
    summary = summary.sort_values("total_cm", ascending=False)

    # ── KPIs ──────────────────────────────────────────────────────────────────
    n_segs = summary["segment"].nunique()
    top_seg = summary.iloc[0]["segment"]
    top_gmv_share = summary.iloc[0]["gmv_share"]
    night_segs = summary[summary["segment"].str.contains("Night")]["n_customers"].sum()

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi("Segments Identified", str(n_segs))
    with c2: kpi("Top Segment by CM",   top_seg)
    with c3: kpi("Top Segment GMV Share", fmt_pct(top_gmv_share))
    with c4: kpi("Night-Segment Customers", fmt_num(night_segs))

    st.markdown("---")

    # ── Segment size & value ──────────────────────────────────────────────────
    st.markdown("### Segment Size and Value")

    col_a, col_b = st.columns(2)
    with col_a:
        fig_size = px.bar(
            summary.sort_values("n_customers", ascending=True),
            x="n_customers", y="segment", orientation="h",
            color="segment",
            color_discrete_map=SEGMENT_COLORS,
            title="Customers per Segment",
            labels={"n_customers": "Customers", "segment": ""},
            text=summary.sort_values("n_customers", ascending=True)["n_customers"].apply(fmt_num),
        )
        fig_size.update_traces(textposition="outside")
        fig_size.update_layout(**base_layout(showlegend=False, height=420))
        st.plotly_chart(fig_size, use_container_width=True)

    with col_b:
        fig_cm = px.bar(
            summary.sort_values("total_cm", ascending=True),
            x="total_cm", y="segment", orientation="h",
            color="segment",
            color_discrete_map=SEGMENT_COLORS,
            title="Total CM by Segment (₹)",
            labels={"total_cm": "Total CM (₹)", "segment": ""},
            text=summary.sort_values("total_cm", ascending=True)["total_cm"].apply(fmt_inr),
        )
        fig_cm.update_traces(textposition="outside")
        fig_cm.update_layout(**base_layout(showlegend=False, height=420))
        st.plotly_chart(fig_cm, use_container_width=True)

    st.markdown("---")

    # ── RFM scatter ───────────────────────────────────────────────────────────
    st.markdown("### RFM Scatter: Recency vs Frequency (coloured by Segment)")

    sample = scored.sample(min(5000, len(scored)), random_state=42)
    fig_scatter = px.scatter(
        sample, x="recency_days", y="frequency",
        color="segment", size="monetary",
        color_discrete_map=SEGMENT_COLORS,
        opacity=0.6,
        title="Customer RFM Map (sample of 5,000)",
        labels={"recency_days": "Recency (days)", "frequency": "Frequency (orders)", "monetary": "GMV (₹)"},
        hover_data={"night_share": True, "total_cm": True},
    )
    fig_scatter.update_layout(**base_layout(height=450))
    st.plotly_chart(fig_scatter, use_container_width=True)

    st.markdown("---")

    # ── Night behaviour by segment ────────────────────────────────────────────
    st.markdown("### Night Behaviour by Segment")

    col_c, col_d = st.columns(2)
    with col_c:
        fig_night = px.bar(
            summary.sort_values("pct_night", ascending=True),
            x="pct_night", y="segment", orientation="h",
            color="segment", color_discrete_map=SEGMENT_COLORS,
            title="% Night Users per Segment",
            labels={"pct_night": "% Night Users", "segment": ""},
            text=summary.sort_values("pct_night", ascending=True)["pct_night"].apply(lambda v: f"{v:.0f}%"),
        )
        fig_night.update_traces(textposition="outside")
        fig_night.update_layout(**base_layout(showlegend=False, height=420))
        st.plotly_chart(fig_night, use_container_width=True)

    with col_d:
        fig_avg_cm = px.bar(
            summary.sort_values("avg_cm", ascending=True),
            x="avg_cm", y="segment", orientation="h",
            color="segment", color_discrete_map=SEGMENT_COLORS,
            title="Avg CM per Customer by Segment (₹)",
            labels={"avg_cm": "Avg CM (₹)", "segment": ""},
            text=summary.sort_values("avg_cm", ascending=True)["avg_cm"].apply(lambda v: f"₹{v:.0f}"),
        )
        fig_avg_cm.add_vline(x=0, line_dash="dash", line_color="#64748b")
        fig_avg_cm.update_traces(textposition="outside")
        fig_avg_cm.update_layout(**base_layout(showlegend=False, height=420))
        st.plotly_chart(fig_avg_cm, use_container_width=True)

    st.markdown("---")

    # ── Segment summary table ─────────────────────────────────────────────────
    st.markdown("### Segment Summary Table")
    st.dataframe(
        summary.rename(columns={
            "segment": "Segment", "n_customers": "Customers",
            "avg_recency": "Avg Recency (d)", "avg_frequency": "Avg Freq",
            "avg_monetary": "Avg GMV (₹)", "avg_cm": "Avg CM (₹)",
            "pct_night": "% Night", "pct_repeat": "% Repeat",
            "gmv_share": "GMV Share %", "cm_share": "CM Share %",
        }),
        use_container_width=True, hide_index=True,
    )

    st.markdown("---")

    # ── Actionable strategies ─────────────────────────────────────────────────
    st.markdown("### Actionable Strategies by Segment")

    selected_seg = st.selectbox(
        "Select a segment to view strategy:",
        options=summary["segment"].tolist(),
        key="seg_select",
    )

    if selected_seg in STRATEGIES:
        priority, strategy = STRATEGIES[selected_seg]
        seg_row = summary[summary["segment"] == selected_seg].iloc[0]

        col_e, col_f = st.columns([1, 2])
        with col_e:
            st.markdown(f"**Priority:** `{priority}`")
            kpi("Customers",    fmt_num(seg_row["n_customers"]))
            kpi("Avg CM (₹)",   fmt_inr(seg_row["avg_cm"], 2))
            kpi("% Night Users",fmt_pct(seg_row["pct_night"]))
            kpi("GMV Share",    fmt_pct(seg_row["gmv_share"]))
        with col_f:
            st.markdown(f"**Strategy:** {strategy}")
            st.markdown(f"**Avg Recency:** {seg_row['avg_recency']:.0f} days | "
                        f"**Avg Frequency:** {seg_row['avg_frequency']:.1f} orders | "
                        f"**Avg GMV:** ₹{seg_row['avg_monetary']:.0f}")
