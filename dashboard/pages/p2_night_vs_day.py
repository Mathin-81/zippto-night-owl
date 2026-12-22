"""
dashboard/pages/p2_night_vs_day.py  —  Night vs Day Deep-Dive
"""
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    PERIOD_COLORS, NIGHT_COL, DAY_COL, POS_COL, NEG_COL, def_box,
)
from dashboard.data import apply_filters


def render(data: dict, filters: dict):
    oe      = apply_filters(data["oe"], filters)
    refunds = data.get("refunds", pd.DataFrame())

    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    since = oe[oe["is_since_launch"]]

    # ── Hourly demand heatmap ─────────────────────────────────────────────────
    st.markdown("### Hourly Demand")
    def_box("Night window: 00:00–03:59 IST (shaded). Data since launch (28 Sep 2026).")

    hourly = since.groupby("hour")["order_id"].count().reset_index(name="orders")
    if hourly.empty:
        st.plotly_chart(empty_fig(), use_container_width=True)
    else:
        colors = [NIGHT_COL if h < 4 else DAY_COL for h in hourly["hour"]]
        fig = go.Figure(go.Bar(
            x=hourly["hour"], y=hourly["orders"],
            marker_color=colors,
            hovertemplate="Hour %{x}:00 — %{y:,} orders<extra></extra>",
        ))
        fig.add_vrect(x0=-0.5, x1=3.5, fillcolor=NIGHT_COL,
                      opacity=0.08, line_width=0, annotation_text="Night window",
                      annotation_position="top left",
                      annotation_font_color=NIGHT_COL)
        fig.update_layout(**base_layout(title="Orders by Hour of Day",
                                        xaxis_title="Hour (IST)",
                                        yaxis_title="Orders",
                                        xaxis=dict(tickmode="linear", dtick=1)))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ── Volume / GMV / AOV by period ─────────────────────────────────────────
    st.markdown("### Volume, GMV & AOV")
    col_a, col_b, col_c = st.columns(3)

    nd = since.groupby("period").agg(
        orders = ("order_id", "count"),
        gmv    = ("gmv",      "sum"),
        aov    = ("gmv",      "mean"),
    ).reset_index()

    with col_a:
        fig2 = px.pie(nd, names="period", values="orders",
                      color="period", color_discrete_map=PERIOD_COLORS,
                      title="Order Share by Period",
                      hole=0.45)
        fig2.update_layout(**base_layout())
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        fig3 = px.bar(nd, x="period", y="gmv", color="period",
                      color_discrete_map=PERIOD_COLORS,
                      title="Total GMV by Period",
                      text=nd["gmv"].apply(fmt_inr),
                      labels={"gmv": "GMV (₹)", "period": ""})
        fig3.update_traces(textposition="outside")
        fig3.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig3, use_container_width=True)

    with col_c:
        fig4 = px.bar(nd, x="period", y="aov", color="period",
                      color_discrete_map=PERIOD_COLORS,
                      title="Average Order Value by Period",
                      text=nd["aov"].apply(lambda v: f"₹{v:.0f}"),
                      labels={"aov": "AOV (₹)", "period": ""})
        fig4.update_traces(textposition="outside")
        fig4.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown("---")

    # ── Refund rate ───────────────────────────────────────────────────────────
    st.markdown("### Refund Rate")
    def_box("Refund rate = orders with a linked refund ÷ total delivered orders.")

    if not refunds.empty and "parent_order_id" in refunds.columns:
        refunded_ids = set(refunds["parent_order_id"].unique())
        since2 = since.copy()
        since2["refunded"] = since2["order_id"].isin(refunded_ids)
        rr = since2.groupby("period").agg(
            orders   = ("order_id",  "count"),
            refunded = ("refunded",  "sum"),
        ).reset_index()
        rr["refund_rate"] = rr["refunded"] / rr["orders"] * 100

        fig5 = px.bar(rr, x="period", y="refund_rate", color="period",
                      color_discrete_map=PERIOD_COLORS,
                      title="Refund Rate by Period (%)",
                      text=rr["refund_rate"].apply(lambda v: f"{v:.2f}%"),
                      labels={"refund_rate": "Refund Rate (%)", "period": ""})
        fig5.update_traces(textposition="outside")
        fig5.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig5, use_container_width=True)
    else:
        st.info("Refund data not available for this filter.")

    st.markdown("---")

    # ── Delivery performance ──────────────────────────────────────────────────
    st.markdown("### Delivery Performance")

    if "on_time" in since.columns:
        perf = since.groupby("period").agg(
            on_time_pct = ("on_time", "mean"),
        ).reset_index()
        perf["on_time_pct"] *= 100

        fig6 = px.bar(perf, x="period", y="on_time_pct", color="period",
                      color_discrete_map=PERIOD_COLORS,
                      title="On-Time Delivery Rate by Period (%)",
                      text=perf["on_time_pct"].apply(lambda v: f"{v:.1f}%"),
                      labels={"on_time_pct": "On-Time (%)", "period": ""})
        fig6.update_traces(textposition="outside")
        fig6.update_layout(**base_layout(showlegend=False, yaxis_range=[0, 110]))
        st.plotly_chart(fig6, use_container_width=True)
    else:
        st.info("On-time delivery column not present in this dataset.")

    st.markdown("---")

    # ── Contribution margin by period ─────────────────────────────────────────
    st.markdown("### Contribution Margin")
    def_box("CM = Net Revenue − Rider Cost − Packaging (₹7) − Night Store Cost. "
            "Night store cost = ₹2,300 / store / night spread over that store-night's orders.")

    cm = since.groupby("period").agg(
        avg_cm   = ("contribution_margin", "mean"),
        total_cm = ("contribution_margin", "sum"),
    ).reset_index()

    col_e, col_f = st.columns(2)
    with col_e:
        colors = [POS_COL if v >= 0 else NEG_COL for v in cm["avg_cm"]]
        fig7 = go.Figure(go.Bar(
            x=cm["period"], y=cm["avg_cm"], marker_color=colors,
            text=[f"₹{v:.2f}" for v in cm["avg_cm"]], textposition="outside",
        ))
        fig7.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig7.update_layout(**base_layout(title="Avg CM per Order (₹)",
                                         showlegend=False, yaxis_title="CM (₹)"))
        st.plotly_chart(fig7, use_container_width=True)

    with col_f:
        colors2 = [POS_COL if v >= 0 else NEG_COL for v in cm["total_cm"]]
        fig8 = go.Figure(go.Bar(
            x=cm["period"], y=cm["total_cm"], marker_color=colors2,
            text=[fmt_inr(v) for v in cm["total_cm"]], textposition="outside",
        ))
        fig8.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig8.update_layout(**base_layout(title="Total CM (₹)",
                                         showlegend=False, yaxis_title="Total CM (₹)"))
        st.plotly_chart(fig8, use_container_width=True)

    # ── Weekly CM trend ───────────────────────────────────────────────────────
    weekly = since.copy()
    weekly["week"] = weekly["created_at_ist"].dt.to_period("W").dt.start_time
    wk_cm = weekly.groupby(["week", "period"])["contribution_margin"].mean().reset_index()
    wk_cm.columns = ["week", "period", "avg_cm"]

    if not wk_cm.empty:
        fig9 = px.line(wk_cm, x="week", y="avg_cm", color="period",
                       color_discrete_map=PERIOD_COLORS,
                       title="Weekly Avg CM per Order: Night vs Day",
                       labels={"week": "Week", "avg_cm": "Avg CM (₹)", "period": "Period"})
        fig9.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig9.update_layout(**base_layout())
        st.plotly_chart(fig9, use_container_width=True)
