"""
dashboard/pages/p9_profitability.py  —  Bonus 3: Night Profitability Opportunity Map
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    NIGHT_COL, CITY_PALETTE, POS_COL, NEG_COL, NEUTRAL, def_box,
)
from dashboard.data import apply_filters

NIGHT_STORE_COST = 2300.0
PACKAGING        = 7.0


def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)
    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    if night.empty:
        st.info("No night orders in selection.")
        return

    grid = data.get("grid", pd.DataFrame())

    st.markdown("### Bonus 3: Night Profitability Opportunity Map")
    def_box(
        "Identifies where night operations are most and least profitable. "
        "Break-even = orders/store-night where CM = 0. "
        "All figures use validated contribution margin (net revenue − rider − packaging − night store cost)."
    )

    # ── City opportunity ──────────────────────────────────────────────────────
    st.markdown("### Most/Least Profitable City")

    city = night.groupby("city").agg(
        night_orders     = ("order_id",                  "count"),
        total_cm         = ("contribution_margin",        "sum"),
        avg_cm           = ("contribution_margin",        "mean"),
        avg_net_rev      = ("net_revenue",                "mean"),
        avg_rider        = ("rider_cost",                 "mean"),
        total_store_cost = ("night_store_cost_per_order", "sum"),
        avg_gmv          = ("gmv",                        "mean"),
    ).round(2).reset_index().sort_values("avg_cm", ascending=False)

    city["cm_rank"] = range(1, len(city) + 1)

    col_a, col_b = st.columns(2)
    with col_a:
        colors = [POS_COL if v >= 0 else NEG_COL for v in city["avg_cm"]]
        fig_city = go.Figure(go.Bar(
            x=city["city"], y=city["avg_cm"],
            marker_color=colors,
            text=city["avg_cm"].apply(lambda v: f"₹{v:.0f}"),
            textposition="outside",
            customdata=city["night_orders"],
            hovertemplate="%{x}<br>Avg CM: ₹%{y:.2f}<br>Orders: %{customdata:,}<extra></extra>",
        ))
        fig_city.add_hline(y=0, line_dash="dash", line_color="#64748b",
                           annotation_text="Break-even", annotation_position="right")
        fig_city.update_layout(**base_layout(
            title="Avg Night CM per Order by City",
            yaxis_title="Avg CM (₹)",
        ))
        st.plotly_chart(fig_city, use_container_width=True)

    with col_b:
        fig_total = px.bar(
            city, x="city", y="total_cm", color="city",
            color_discrete_map=CITY_PALETTE,
            title="Total Night CM by City (₹)",
            labels={"total_cm": "Total CM (₹)", "city": ""},
            text=city["total_cm"].apply(lambda v: fmt_inr(v)),
        )
        fig_total.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig_total.update_traces(textposition="outside")
        fig_total.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig_total, use_container_width=True)

    best_city  = city.iloc[0]["city"]
    worst_city = city.iloc[-1]["city"]
    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi("Most Profitable City",  best_city)
    with c2: kpi("Best Avg CM",           fmt_inr(city.iloc[0]["avg_cm"], 2))
    with c3: kpi("Worst City",            worst_city)
    with c4: kpi("Worst Avg CM",          fmt_inr(city.iloc[-1]["avg_cm"], 2))

    st.markdown("---")

    # ── Hour opportunity ──────────────────────────────────────────────────────
    st.markdown("### Most Profitable Night Hour")

    night["hour"] = night["created_at_ist"].dt.hour
    hour = night.groupby("hour").agg(
        orders         = ("order_id",                  "count"),
        avg_cm         = ("contribution_margin",        "mean"),
        avg_net_rev    = ("net_revenue",                "mean"),
        avg_rider      = ("rider_cost",                 "mean"),
        avg_store_cost = ("night_store_cost_per_order", "mean"),
        total_cm       = ("contribution_margin",        "sum"),
    ).round(2).reset_index()
    hour["order_share_pct"] = (hour["orders"] / hour["orders"].sum() * 100).round(1)

    col_c, col_d = st.columns(2)
    with col_c:
        fig_hour = go.Figure()
        fig_hour.add_trace(go.Bar(
            name="Avg CM", x=hour["hour"].apply(lambda h: f"{h:02d}:00"),
            y=hour["avg_cm"],
            marker_color=[POS_COL if v >= 0 else NEG_COL for v in hour["avg_cm"]],
            text=hour["avg_cm"].apply(lambda v: f"₹{v:.0f}"),
            textposition="outside",
        ))
        fig_hour.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig_hour.update_layout(**base_layout(
            title="Avg Night CM per Order by Hour",
            xaxis_title="Hour (IST)", yaxis_title="Avg CM (₹)",
        ))
        st.plotly_chart(fig_hour, use_container_width=True)

    with col_d:
        fig_cost_stack = go.Figure()
        hours_lbl = hour["hour"].apply(lambda h: f"{h:02d}:00")
        fig_cost_stack.add_trace(go.Bar(name="Rider Cost",   x=hours_lbl, y=hour["avg_rider"],      marker_color=NEG_COL))
        fig_cost_stack.add_trace(go.Bar(name="Store Cost",   x=hours_lbl, y=hour["avg_store_cost"], marker_color="#f97316"))
        fig_cost_stack.add_trace(go.Bar(name="Net Revenue",  x=hours_lbl, y=hour["avg_net_rev"],    marker_color=POS_COL))
        fig_cost_stack.update_layout(**base_layout(
            title="Cost vs Revenue Breakdown by Hour",
            xaxis_title="Hour (IST)", yaxis_title="₹ per Order",
            barmode="overlay",
        ))
        st.plotly_chart(fig_cost_stack, use_container_width=True)

    best_hour = hour.loc[hour["avg_cm"].idxmax(), "hour"]
    st.info(f"**Best night hour by CM:** {best_hour:02d}:00 — "
            f"avg CM = ₹{hour.loc[hour['avg_cm'].idxmax(), 'avg_cm']:.2f}. "
            f"All night hours carry ₹58 rider cost; CM differences are driven by GMV mix.")

    st.markdown("---")

    # ── Store opportunity ─────────────────────────────────────────────────────
    st.markdown("### Store Profitability & Break-Even")

    store = night.groupby(["store_id", "city"]).agg(
        night_orders     = ("order_id",                  "count"),
        total_cm         = ("contribution_margin",        "sum"),
        avg_cm           = ("contribution_margin",        "mean"),
        avg_net_rev      = ("net_revenue",                "mean"),
        avg_rider        = ("rider_cost",                 "mean"),
        total_store_cost = ("night_store_cost_per_order", "sum"),
    ).round(2).reset_index()

    if not grid.empty:
        nights_per = grid.groupby("store_id")["night_date"].count().reset_index(name="nights_operated")
        store = store.merge(nights_per, on="store_id", how="left")
        store["avg_orders_per_night"] = (store["night_orders"] / store["nights_operated"]).round(1)
    else:
        store["avg_orders_per_night"] = np.nan

    store["cm_before_store"] = store["avg_net_rev"] - store["avg_rider"] - PACKAGING
    store["breakeven_orders"] = np.where(
        store["cm_before_store"] > 0,
        (NIGHT_STORE_COST / store["cm_before_store"]).round(1),
        np.inf,
    )
    store["breakeven_gap"] = (store["avg_orders_per_night"] - store["breakeven_orders"]).round(1)
    store["is_profitable"] = store["total_cm"] > 0
    store = store.sort_values("avg_cm", ascending=False)

    fig_store = px.scatter(
        store, x="avg_orders_per_night", y="avg_cm",
        color="city", size="night_orders",
        color_discrete_map=CITY_PALETTE,
        text="store_id",
        title="Store Night Profitability: Avg CM vs Avg Orders/Night",
        labels={"avg_orders_per_night": "Avg Orders / Store-Night",
                "avg_cm": "Avg CM per Order (₹)", "city": "City"},
        hover_data={"total_cm": True, "breakeven_orders": True},
    )
    fig_store.add_hline(y=0, line_dash="dash", line_color="#64748b",
                        annotation_text="CM = 0", annotation_position="right")
    fig_store.update_traces(textposition="top center")
    fig_store.update_layout(**base_layout())
    st.plotly_chart(fig_store, use_container_width=True)

    n_profitable   = store["is_profitable"].sum()
    n_unprofitable = (~store["is_profitable"]).sum()
    c1, c2, c3 = st.columns(3)
    with c1: kpi("Profitable Stores",   str(n_profitable))
    with c2: kpi("Unprofitable Stores", str(n_unprofitable))
    with c3:
        if not store["breakeven_orders"].replace(np.inf, np.nan).dropna().empty:
            be_median = store["breakeven_orders"].replace(np.inf, np.nan).median()
            kpi("Median Break-Even Orders/Night", f"{be_median:.1f}")

    with st.expander("Store break-even detail"):
        display_cols = ["store_id", "city", "night_orders", "avg_cm",
                        "avg_orders_per_night", "breakeven_orders", "breakeven_gap", "is_profitable"]
        available = [c for c in display_cols if c in store.columns]
        st.dataframe(store[available].rename(columns={
            "store_id": "Store", "city": "City",
            "night_orders": "Night Orders", "avg_cm": "Avg CM (₹)",
            "avg_orders_per_night": "Avg Orders/Night",
            "breakeven_orders": "Break-Even Orders",
            "breakeven_gap": "Gap to Break-Even",
            "is_profitable": "Profitable",
        }), use_container_width=True, hide_index=True)

    st.markdown("---")

    # ── Rider cost optimisation ───────────────────────────────────────────────
    st.markdown("### Rider Cost Optimisation Scenarios")
    def_box(
        "Night hours 00–03 carry ₹58/order rider cost. Shoulder hours 04–05 carry ₹42/order. "
        "Scenarios show potential savings from shifting a fraction of 00:00 orders to 04:00. "
        "These are hypothetical — actual demand shifting is not guaranteed."
    )

    h0_orders = int(night[night["hour"] == 0]["order_id"].count())
    current_rider = float(night["rider_cost"].sum())

    rider_rows = []
    for pct in [0.05, 0.10, 0.20, 0.30]:
        shifted = h0_orders * pct
        saving  = shifted * (58 - 42)
        rider_rows.append({
            "Scenario":              f"Shift {pct:.0%} of 00:00 orders to 04:00",
            "Orders Shifted":        round(shifted),
            "Rider Saving (₹)":      round(saving, 0),
            "Saving %":              round(saving / current_rider * 100, 2),
        })
    # Close 00:00 entirely
    h0_rider = float(night[night["hour"] == 0]["rider_cost"].sum())
    rider_rows.append({
        "Scenario":          "Close 00:00 hour entirely",
        "Orders Shifted":    h0_orders,
        "Rider Saving (₹)":  round(h0_rider, 0),
        "Saving %":          round(h0_rider / current_rider * 100, 2),
    })

    rider_df = pd.DataFrame(rider_rows)
    fig_rider = px.bar(
        rider_df, x="Scenario", y="Rider Saving (₹)",
        color="Saving %", color_continuous_scale="Greens",
        title="Rider Cost Savings by Scenario",
        text=rider_df["Rider Saving (₹)"].apply(lambda v: fmt_inr(v)),
    )
    fig_rider.update_traces(textposition="outside")
    fig_rider.update_layout(**base_layout(xaxis_tickangle=-20))
    st.plotly_chart(fig_rider, use_container_width=True)

    st.markdown("---")

    # ── Selective free delivery ───────────────────────────────────────────────
    st.markdown("### Selective Free Delivery Opportunity")
    def_box(
        "Which customer value segments benefit most from targeted free delivery? "
        "Segments based on total GMV tertiles. "
        "Compares avg CM for free_delivery vs control within each segment."
    )

    experiment = data.get("experiment", pd.DataFrame())
    if experiment.empty or "experiment_group" not in oe.columns:
        st.info("Experiment data not available.")
        return

    since_all = oe[oe["is_since_launch"]].copy()
    night_exp = since_all[since_all["is_night"]].copy()

    cust_gmv = since_all.groupby("customer_id")["gmv"].sum()
    q33, q67 = cust_gmv.quantile([0.33, 0.67])

    def value_tier(gmv):
        if gmv <= q33: return "Low Value"
        if gmv <= q67: return "Mid Value"
        return "High Value"

    cust_tier = cust_gmv.apply(value_tier).reset_index()
    cust_tier.columns = ["customer_id", "value_tier"]
    night_exp = night_exp.merge(cust_tier, on="customer_id", how="left")

    seg = night_exp.groupby(["value_tier", "experiment_group"]).agg(
        orders  = ("order_id",            "count"),
        avg_cm  = ("contribution_margin", "mean"),
        avg_gmv = ("gmv",                 "mean"),
    ).round(2).reset_index()

    fig_seg = px.bar(
        seg, x="value_tier", y="avg_cm", color="experiment_group",
        barmode="group",
        color_discrete_map={"free_delivery": "#8b5cf6", "control": "#06b6d4"},
        title="Avg Night CM by Customer Value Tier & Experiment Group",
        labels={"avg_cm": "Avg CM (₹)", "value_tier": "Value Tier", "experiment_group": "Group"},
        text=seg["avg_cm"].apply(lambda v: f"₹{v:.0f}"),
        category_orders={"value_tier": ["Low Value", "Mid Value", "High Value"]},
    )
    fig_seg.add_hline(y=0, line_dash="dash", line_color="#64748b")
    fig_seg.update_traces(textposition="outside")
    fig_seg.update_layout(**base_layout())
    st.plotly_chart(fig_seg, use_container_width=True)

    def_box(
        "Recommendation: if free delivery is re-introduced, target High Value customers only. "
        "They generate higher GMV per order, making the fee waiver more likely to be offset "
        "by incremental contribution margin. Avoid blanket free delivery for Low Value segments."
    )
