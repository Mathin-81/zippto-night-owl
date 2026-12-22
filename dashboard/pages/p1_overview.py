"""
dashboard/pages/p1_overview.py  —  Executive Overview
"""
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    PERIOD_COLORS, POS_COL, NEG_COL, def_box,
)
from dashboard.data import apply_filters


def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)

    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    # ── Top KPIs ──────────────────────────────────────────────────────────────
    st.markdown("### Key Performance Indicators")

    total_orders = len(oe)
    total_gmv    = oe["gmv"].sum()
    net_gmv      = oe["net_gmv"].sum()
    aov          = oe["gmv"].mean()
    avg_cm       = oe["contribution_margin"].mean()
    night_share  = oe["is_night"].mean() * 100
    cust_orders  = oe.groupby("customer_id")["order_id"].count()
    repeat_rate  = (cust_orders >= 2).mean() * 100
    on_time_pct  = oe["on_time"].mean() * 100 if "on_time" in oe.columns else None

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi("Total Delivered Orders", fmt_num(total_orders),
            help="Count of all delivered orders after cleaning.")
    with c2:
        kpi("Total GMV", fmt_inr(total_gmv),
            help="Gross Merchandise Value before discounts.")
    with c3:
        kpi("Net GMV", fmt_inr(net_gmv),
            help="GMV − discounts − refunds.")
    with c4:
        kpi("Average Order Value", fmt_inr(aov, 0),
            help="Mean GMV per delivered order.")

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        kpi("Avg Contribution Margin", fmt_inr(avg_cm, 2),
            help="Net revenue − rider cost − packaging − night store cost.")
    with c6:
        kpi("Night Order Share", fmt_pct(night_share),
            help="% of orders placed 00:00–03:59 IST since launch.")
    with c7:
        kpi("Repeat Rate", fmt_pct(repeat_rate),
            help="% of customers with ≥2 orders in the filtered period.")
    with c8:
        if on_time_pct is not None:
            kpi("On-Time Delivery", fmt_pct(on_time_pct),
                help="% of orders delivered within the promised window.")
        else:
            kpi("On-Time Delivery", "N/A")

    st.markdown("---")

    # ── Night vs Day comparison ───────────────────────────────────────────────
    st.markdown("### Night vs Day Comparison (Since Launch)")

    since = oe[oe["is_since_launch"]]
    if since.empty:
        st.info("No since-launch orders in selection.")
        return

    nd = since.groupby("period").agg(
        orders  = ("order_id",            "count"),
        gmv     = ("gmv",                 "sum"),
        net_gmv = ("net_gmv",             "sum"),
        aov     = ("gmv",                 "mean"),
        avg_cm  = ("contribution_margin", "mean"),
    ).reset_index()

    col_a, col_b = st.columns(2)

    with col_a:
        fig = go.Figure()
        for _, row in nd.iterrows():
            fig.add_trace(go.Bar(
                name=row["period"], x=[row["period"]], y=[row["orders"]],
                marker_color=PERIOD_COLORS.get(row["period"], "#64748b"),
                text=[fmt_num(row["orders"])], textposition="outside",
            ))
        fig.update_layout(**base_layout(title="Order Volume by Period",
                                        showlegend=False, yaxis_title="Orders"))
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        fig2 = go.Figure()
        for _, row in nd.iterrows():
            fig2.add_trace(go.Bar(
                name=row["period"], x=[row["period"]], y=[row["aov"]],
                marker_color=PERIOD_COLORS.get(row["period"], "#64748b"),
                text=[f"₹{row['aov']:.0f}"], textposition="outside",
            ))
        fig2.update_layout(**base_layout(title="Average Order Value by Period",
                                         showlegend=False, yaxis_title="AOV (₹)"))
        st.plotly_chart(fig2, use_container_width=True)

    col_c, col_d = st.columns(2)

    with col_c:
        colors = [POS_COL if v >= 0 else NEG_COL for v in nd["avg_cm"]]
        fig3 = go.Figure(go.Bar(
            x=nd["period"], y=nd["avg_cm"],
            marker_color=colors,
            text=[f"₹{v:.2f}" for v in nd["avg_cm"]],
            textposition="outside",
        ))
        fig3.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig3.update_layout(**base_layout(title="Avg Contribution Margin / Order",
                                         showlegend=False, yaxis_title="CM (₹)"))
        st.plotly_chart(fig3, use_container_width=True)

    with col_d:
        weekly = since.copy()
        weekly["week"] = weekly["created_at_ist"].dt.to_period("W").dt.start_time
        wk = weekly.groupby(["week", "period"])["order_id"].count().reset_index(name="orders")
        if wk.empty:
            st.plotly_chart(empty_fig(), use_container_width=True)
        else:
            fig4 = px.line(wk, x="week", y="orders", color="period",
                           color_discrete_map=PERIOD_COLORS,
                           title="Weekly Order Trend: Night vs Day",
                           labels={"week": "Week", "orders": "Orders", "period": "Period"})
            fig4.update_layout(**base_layout())
            st.plotly_chart(fig4, use_container_width=True)

    # ── Summary table ─────────────────────────────────────────────────────────
    st.markdown("### Period Summary")
    def_box("Net Revenue = 22% × (GMV − discount − refund) + delivery fee. "
            "Contribution Margin = Net Revenue − rider cost − packaging (₹7) − night store cost.")

    display = nd.copy()
    display["Orders"]  = display["orders"].apply(fmt_num)
    display["GMV"]     = display["gmv"].apply(fmt_inr)
    display["Net GMV"] = display["net_gmv"].apply(fmt_inr)
    display["AOV"]     = display["aov"].apply(lambda v: f"₹{v:.0f}")
    display["Avg CM"]  = display["avg_cm"].apply(lambda v: f"₹{v:.2f}")
    st.dataframe(
        display[["period", "Orders", "GMV", "Net GMV", "AOV", "Avg CM"]].rename(
            columns={"period": "Period"}),
        use_container_width=True, hide_index=True,
    )
