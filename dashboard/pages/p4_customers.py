"""
dashboard/pages/p4_customers.py  —  Customer Analysis
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    NIGHT_COL, DAY_COL, POS_COL, CITY_PALETTE, def_box,
)
from dashboard.data import apply_filters, apply_user_filters


def render(data: dict, filters: dict):
    oe       = apply_filters(data["oe"], filters)
    user_df  = apply_user_filters(data["user_df"], filters)

    if oe.empty or user_df.empty:
        st.warning("No data matches the current filters.")
        return

    since = oe[oe["is_since_launch"]]

    # ── Top KPIs ──────────────────────────────────────────────────────────────
    st.markdown("### Customer KPIs (Since Launch)")

    cust_orders = since.groupby("customer_id")["order_id"].count()
    repeat_rate = (cust_orders >= 2).mean() * 100
    avg_freq    = cust_orders.mean()
    night_users = since[since["is_night"]]["customer_id"].nunique()
    total_users = since["customer_id"].nunique()
    night_user_pct = night_users / total_users * 100 if total_users else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi("Unique Customers", fmt_num(total_users),
            help="Distinct customers with ≥1 delivered order since launch.")
    with c2:
        kpi("Repeat Rate", fmt_pct(repeat_rate),
            help="% of customers with ≥2 orders since launch.")
    with c3:
        kpi("Avg Orders / Customer", f"{avg_freq:.2f}",
            help="Mean delivered orders per active customer since launch.")
    with c4:
        kpi("Night Users", fmt_pct(night_user_pct),
            help="% of active customers who placed ≥1 night order.")

    st.markdown("---")

    # ── Order frequency distribution ─────────────────────────────────────────
    st.markdown("### Customer Order Frequency")
    def_box("Distribution of how many orders each customer placed since launch.")

    freq = cust_orders.value_counts().sort_index().reset_index()
    freq.columns = ["order_count", "customers"]
    freq = freq[freq["order_count"] <= 20]  # cap display at 20

    fig_freq = go.Figure(go.Bar(
        x=freq["order_count"], y=freq["customers"],
        marker_color=NIGHT_COL,
        hovertemplate="Orders: %{x}<br>Customers: %{y:,}<extra></extra>",
    ))
    fig_freq.update_layout(**base_layout(
        title="Customer Frequency Distribution (capped at 20 orders)",
        xaxis_title="Number of Orders", yaxis_title="Customers",
        xaxis=dict(tickmode="linear", dtick=1),
    ))
    st.plotly_chart(fig_freq, use_container_width=True)

    st.markdown("---")

    # ── Night users vs non-night users ────────────────────────────────────────
    st.markdown("### Night Users vs Non-Night Users")
    def_box("Night user = placed ≥1 order between 00:00–03:59 IST since launch.")

    night_cust = set(since[since["is_night"]]["customer_id"].unique())
    since2 = since.copy()
    since2["user_type"] = since2["customer_id"].apply(
        lambda c: "Night User" if c in night_cust else "Day-Only User"
    )

    comp = since2.groupby("user_type").agg(
        customers = ("customer_id", "nunique"),
        orders    = ("order_id",    "count"),
        avg_gmv   = ("gmv",         "mean"),
        avg_cm    = ("contribution_margin", "mean"),
    ).reset_index()

    col_a, col_b = st.columns(2)
    with col_a:
        fig_ut = px.pie(comp, names="user_type", values="customers",
                        color="user_type",
                        color_discrete_map={"Night User": NIGHT_COL, "Day-Only User": DAY_COL},
                        title="Customer Split: Night vs Day-Only",
                        hole=0.45)
        fig_ut.update_layout(**base_layout())
        st.plotly_chart(fig_ut, use_container_width=True)

    with col_b:
        fig_aov = px.bar(comp, x="user_type", y="avg_gmv",
                         color="user_type",
                         color_discrete_map={"Night User": NIGHT_COL, "Day-Only User": DAY_COL},
                         title="Avg Order Value: Night vs Day-Only Users",
                         text=comp["avg_gmv"].apply(lambda v: f"₹{v:.0f}"),
                         labels={"avg_gmv": "Avg GMV (₹)", "user_type": ""})
        fig_aov.update_traces(textposition="outside")
        fig_aov.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig_aov, use_container_width=True)

    st.markdown("---")

    # ── Cohort retention ──────────────────────────────────────────────────────
    st.markdown("### Weekly Cohort Retention")
    def_box("Cohort = week of first order since launch. "
            "Retention = % of cohort customers who ordered in each subsequent week.")

    since3 = since.copy()
    since3["week"] = since3["created_at_ist"].dt.to_period("W").dt.start_time

    first_order = since3.groupby("customer_id")["week"].min().reset_index()
    first_order.columns = ["customer_id", "cohort_week"]
    since3 = since3.merge(first_order, on="customer_id")
    since3["weeks_since"] = (
        (since3["week"] - since3["cohort_week"]).dt.days // 7
    ).clip(lower=0)

    cohort_size = first_order.groupby("cohort_week")["customer_id"].count()
    retention = (
        since3.groupby(["cohort_week", "weeks_since"])["customer_id"]
        .nunique()
        .reset_index()
    )
    retention["cohort_size"] = retention["cohort_week"].map(cohort_size)
    retention["retention_pct"] = retention["customer_id"] / retention["cohort_size"] * 100

    # Pivot for heatmap
    pivot = retention.pivot(index="cohort_week", columns="weeks_since",
                            values="retention_pct").fillna(0)
    pivot.index = pivot.index.astype(str).str[:10]

    if pivot.empty or pivot.shape[1] < 2:
        st.info("Not enough weeks to build a cohort table.")
    else:
        fig_coh = go.Figure(go.Heatmap(
            z=pivot.values,
            x=[f"Week +{c}" for c in pivot.columns],
            y=pivot.index.tolist(),
            colorscale="Blues",
            text=[[f"{v:.0f}%" for v in row] for row in pivot.values],
            texttemplate="%{text}",
            hovertemplate="Cohort: %{y}<br>%{x}<br>Retention: %{z:.1f}%<extra></extra>",
            colorbar=dict(title="Retention %"),
        ))
        fig_coh.update_layout(**base_layout(
            title="Weekly Cohort Retention Heatmap",
            xaxis_title="Weeks Since First Order",
            yaxis_title="Cohort (First Order Week)",
            height=max(300, len(pivot) * 30 + 100),
        ))
        st.plotly_chart(fig_coh, use_container_width=True)

    st.markdown("---")

    # ── Daytime purchasing behaviour of night users ───────────────────────────
    st.markdown("### Daytime Behaviour of Night Users")
    def_box("Do night users also order more during the day? "
            "Comparing day-order frequency for night vs day-only users.")

    day_orders = since[~since["is_night"]].copy()
    day_orders["user_type"] = day_orders["customer_id"].apply(
        lambda c: "Night User" if c in night_cust else "Day-Only User"
    )
    day_freq = day_orders.groupby(["customer_id", "user_type"])["order_id"].count().reset_index()
    day_freq.columns = ["customer_id", "user_type", "day_orders"]

    fig_day = px.box(
        day_freq, x="user_type", y="day_orders", color="user_type",
        color_discrete_map={"Night User": NIGHT_COL, "Day-Only User": DAY_COL},
        title="Day-Order Frequency: Night Users vs Day-Only Users",
        labels={"day_orders": "Day Orders", "user_type": ""},
        points=False,
    )
    fig_day.update_layout(**base_layout(showlegend=False))
    st.plotly_chart(fig_day, use_container_width=True)
