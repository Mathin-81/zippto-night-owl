"""
dashboard/pages/p3_unit_economics.py  —  Unit Economics
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    PERIOD_COLORS, CITY_PALETTE, POS_COL, NEG_COL, NIGHT_COL, NEUTRAL, def_box,
)
from dashboard.data import apply_filters


def _waterfall_fig(steps: list[tuple], title: str) -> go.Figure:
    labels = [s[0] for s in steps]
    values = [s[1] for s in steps]

    # Build running measure list
    measures = []
    for lbl in labels:
        if lbl.startswith("="):
            measures.append("total")
        else:
            measures.append("relative")

    colors = []
    for lbl, val in zip(labels, values):
        if lbl.startswith("="):
            colors.append("#6366f1")
        elif val >= 0:
            colors.append(POS_COL)
        else:
            colors.append(NEG_COL)

    fig = go.Figure(go.Waterfall(
        name="", orientation="v",
        measure=measures,
        x=labels, y=values,
        connector=dict(line=dict(color="#334155", width=1)),
        increasing=dict(marker_color=POS_COL),
        decreasing=dict(marker_color=NEG_COL),
        totals=dict(marker_color="#6366f1"),
        text=[fmt_inr(v) for v in values],
        textposition="outside",
    ))
    fig.update_layout(**base_layout(title=title, yaxis_title="₹"))
    return fig


def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)

    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    since = oe[oe["is_since_launch"]]

    # ── Top-level KPIs ────────────────────────────────────────────────────────
    st.markdown("### Unit Economics Summary (Since Launch)")
    def_box("All metrics computed on since-launch orders only (28 Sep 2026 onwards).")

    if since.empty:
        st.info("No since-launch orders in selection.")
        return

    nd = since.groupby("period").agg(
        orders   = ("order_id",                  "count"),
        net_rev  = ("net_revenue",               "sum"),
        rider    = ("rider_cost",                "sum"),
        pkg      = ("packaging_cost",            "sum"),
        store    = ("night_store_cost_per_order", "sum"),
        total_cm = ("contribution_margin",        "sum"),
        avg_cm   = ("contribution_margin",        "mean"),
    ).reset_index()

    for _, row in nd.iterrows():
        st.markdown(f"**{row['period']} orders**")
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1: kpi("Orders", fmt_num(row["orders"]))
        with c2: kpi("Net Revenue", fmt_inr(row["net_rev"]))
        with c3: kpi("Total CM", fmt_inr(row["total_cm"]))
        with c4: kpi("Avg CM / Order", fmt_inr(row["avg_cm"], 2))
        with c5: kpi("CM Margin", fmt_pct(row["total_cm"] / row["net_rev"] * 100 if row["net_rev"] else 0))

    st.markdown("---")

    # ── Waterfall charts ──────────────────────────────────────────────────────
    st.markdown("### Margin Waterfall")

    def build_wf_steps(df: pd.DataFrame) -> list[tuple]:
        return [
            ("GMV",                   df["gmv"].sum()),
            ("- Discounts",          -df["discount"].sum()),
            ("- Refunds",            -df["refund_abs"].sum()),
            ("= Net GMV",             df["net_gmv"].sum()),
            ("Net Revenue",           df["net_revenue"].sum()),
            ("- Rider Cost",         -df["rider_cost"].sum()),
            ("- Packaging",          -df["packaging_cost"].sum()),
            ("- Night Store",        -df["night_store_cost_per_order"].sum()),
            ("= Contribution Margin", df["contribution_margin"].sum()),
        ]

    tab_all, tab_night, tab_day = st.tabs(["All Orders", "Night Only", "Day Only"])
    with tab_all:
        st.plotly_chart(_waterfall_fig(build_wf_steps(since), "All Orders — Margin Waterfall"),
                        use_container_width=True)
    with tab_night:
        night_df = since[since["is_night"]]
        if night_df.empty:
            st.plotly_chart(empty_fig(), use_container_width=True)
        else:
            st.plotly_chart(_waterfall_fig(build_wf_steps(night_df), "Night Orders — Margin Waterfall"),
                            use_container_width=True)
    with tab_day:
        day_df = since[~since["is_night"]]
        if day_df.empty:
            st.plotly_chart(empty_fig(), use_container_width=True)
        else:
            st.plotly_chart(_waterfall_fig(build_wf_steps(day_df), "Day Orders — Margin Waterfall"),
                            use_container_width=True)

    st.markdown("---")

    # ── Margin by city ────────────────────────────────────────────────────────
    st.markdown("### Margin by City")

    city_cm = since.groupby(["city", "period"]).agg(
        avg_cm = ("contribution_margin", "mean"),
        orders = ("order_id",            "count"),
    ).reset_index()

    if city_cm.empty:
        st.plotly_chart(empty_fig(), use_container_width=True)
    else:
        fig_city = px.bar(
            city_cm, x="city", y="avg_cm", color="period",
            barmode="group", color_discrete_map=PERIOD_COLORS,
            title="Avg CM per Order by City & Period",
            labels={"avg_cm": "Avg CM (₹)", "city": "City", "period": "Period"},
            text=city_cm["avg_cm"].apply(lambda v: f"₹{v:.0f}"),
        )
        fig_city.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig_city.update_traces(textposition="outside")
        fig_city.update_layout(**base_layout())
        st.plotly_chart(fig_city, use_container_width=True)

    st.markdown("---")

    # ── Margin by hour band ───────────────────────────────────────────────────
    st.markdown("### Margin by Hour Band")

    hour_cm = since.groupby("hour_band").agg(
        avg_cm = ("contribution_margin", "mean"),
        orders = ("order_id",            "count"),
    ).reset_index()
    hour_cm["hour_band"] = hour_cm["hour_band"].astype(str)

    band_order = ["Night (00-03)", "Shoulder (04-05)", "Morning (06-11)",
                  "Afternoon (12-17)", "Evening (18-21)", "Late (22-23)"]
    present = [b for b in band_order if b in hour_cm["hour_band"].values]
    hour_cm["hour_band"] = pd.Categorical(hour_cm["hour_band"], categories=present, ordered=True)
    hour_cm = hour_cm.sort_values("hour_band").dropna(subset=["hour_band"])

    colors = [NEG_COL if v < 0 else POS_COL for v in hour_cm["avg_cm"]]
    fig_hour = go.Figure(go.Bar(
        x=hour_cm["hour_band"].astype(str), y=hour_cm["avg_cm"],
        marker_color=colors,
        text=[f"₹{v:.0f}" for v in hour_cm["avg_cm"]],
        textposition="outside",
        customdata=hour_cm["orders"],
        hovertemplate="%{x}<br>Avg CM: ₹%{y:.2f}<br>Orders: %{customdata:,}<extra></extra>",
    ))
    fig_hour.add_hline(y=0, line_dash="dash", line_color="#64748b")
    fig_hour.update_layout(**base_layout(title="Avg CM per Order by Hour Band",
                                         yaxis_title="Avg CM (₹)"))
    st.plotly_chart(fig_hour, use_container_width=True)

    st.markdown("---")

    # ── Store-level economics ─────────────────────────────────────────────────
    st.markdown("### Store-Level Economics")

    store_cm = since.groupby(["store_id", "city"]).agg(
        orders   = ("order_id",            "count"),
        avg_cm   = ("contribution_margin", "mean"),
        total_cm = ("contribution_margin", "sum"),
    ).reset_index().sort_values("avg_cm")

    if store_cm.empty:
        st.plotly_chart(empty_fig(), use_container_width=True)
    else:
        fig_store = px.bar(
            store_cm, x="store_id", y="avg_cm", color="city",
            color_discrete_map=CITY_PALETTE,
            title="Avg CM per Order by Store",
            labels={"avg_cm": "Avg CM (₹)", "store_id": "Store"},
            hover_data={"orders": True, "total_cm": True},
        )
        fig_store.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig_store.update_layout(**base_layout())
        st.plotly_chart(fig_store, use_container_width=True)

    st.markdown("---")

    # ── Night store cost allocation ───────────────────────────────────────────
    st.markdown("### Fixed Night Store Cost Allocation")
    def_box("₹2,300 per night-enabled store per night since launch, "
            "divided equally across that store-night's orders. "
            "16 stores × 56 nights = ₹20.6L total fixed cost.")

    grid = data.get("grid", pd.DataFrame())
    if not grid.empty:
        grid_filt = grid.copy()
        if filters.get("stores"):
            grid_filt = grid_filt[grid_filt["store_id"].isin(filters["stores"])]

        store_summary = grid_filt.groupby("store_id").agg(
            total_nights  = ("night_date",    "count"),
            total_orders  = ("night_orders",  "sum"),
            avg_orders    = ("night_orders",  "mean"),
            avg_cost_per  = ("cost_per_order","mean"),
        ).reset_index()

        fig_alloc = px.scatter(
            store_summary, x="avg_orders", y="avg_cost_per",
            text="store_id", size="total_orders",
            title="Night Store Cost per Order vs Avg Nightly Orders",
            labels={"avg_orders": "Avg Orders / Store-Night",
                    "avg_cost_per": "Avg Cost per Order (₹)",
                    "store_id": "Store"},
            color_discrete_sequence=["#6366f1"],
        )
        fig_alloc.update_traces(textposition="top center")
        fig_alloc.update_layout(**base_layout())
        st.plotly_chart(fig_alloc, use_container_width=True)

    st.markdown("---")

    # ── Break-even analysis ───────────────────────────────────────────────────
    st.markdown("### Break-Even Analysis")
    def_box("Break-even = orders/store-night where CM = 0. "
            "Formula: N = ₹2,300 ÷ (avg net revenue − avg rider cost − ₹7 packaging).")

    be = data.get("breakeven", {})
    if be:
        c1, c2, c3 = st.columns(3)
        with c1:
            kpi("Break-Even Orders / Store-Night",
                str(be.get("breakeven_orders_per_store_night", "N/A")),
                help="Orders needed per store-night to reach CM = 0.")
        with c2:
            actual = be.get("actual_avg_orders_per_store_night", 0)
            kpi("Actual Avg Orders / Store-Night", str(round(actual, 1)),
                help="Observed average across all 896 store-nights.")
        with c3:
            gap = be.get("breakeven_gap", 0)
            kpi("Gap to Break-Even", str(round(gap, 1)),
                delta=f"{gap:+.1f} orders",
                delta_color="normal" if gap >= 0 else "inverse",
                help="Positive = above break-even. Negative = below.")

    # Sensitivity chart
    sensitivity = data.get("sensitivity", pd.DataFrame())
    if not sensitivity.empty:
        fig_sens = go.Figure()
        colors_s = [NEG_COL if v < 0 else POS_COL for v in sensitivity["cm_per_order"]]
        fig_sens.add_trace(go.Bar(
            x=sensitivity["volume_multiplier"].apply(lambda v: f"{v:.0%}"),
            y=sensitivity["cm_per_order"],
            marker_color=colors_s,
            text=[f"₹{v:.2f}" for v in sensitivity["cm_per_order"]],
            textposition="outside",
            name="CM / Order",
        ))
        fig_sens.add_hline(y=0, line_dash="dash", line_color="#64748b",
                           annotation_text="Break-even", annotation_position="right")
        fig_sens.update_layout(**base_layout(
            title="Sensitivity: Night CM/Order at Different Volume Levels",
            xaxis_title="Volume vs Actual",
            yaxis_title="CM per Order (₹)",
        ))
        st.plotly_chart(fig_sens, use_container_width=True)
