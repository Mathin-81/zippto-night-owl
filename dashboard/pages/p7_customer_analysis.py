"""
dashboard/pages/p7_customer_analysis.py  —  Bonus 1: Daytime Behaviour of Night Users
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


def render(data: dict, filters: dict):
    oe = apply_filters(data["oe"], filters)
    if oe.empty:
        st.warning("No data matches the current filters.")
        return

    since = oe[oe["is_since_launch"]].copy()
    pre   = oe[~oe["is_since_launch"]].copy()

    night_customers = set(since[since["is_night"]]["customer_id"].unique())

    st.markdown("### Bonus 1: Daytime Behaviour of Night Users")
    def_box(
        "Do customers who place night orders also buy more during the day? "
        "Pre/post comparisons and matched quintile analysis are used to reduce selection bias. "
        "All findings are associative — not causal."
    )

    # ── KPIs ──────────────────────────────────────────────────────────────────
    n_night = len(night_customers)
    n_day   = since["customer_id"].nunique() - n_night

    since["user_type"] = since["customer_id"].apply(
        lambda c: "Night User" if c in night_customers else "Day-Only User"
    )

    profile = since.groupby("user_type").agg(
        avg_orders = ("order_id",            "count"),
        avg_gmv    = ("gmv",                 "mean"),
        avg_cm     = ("contribution_margin", "mean"),
    ).reset_index()

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi("Night Users", fmt_num(n_night), help="Placed ≥1 night order since launch.")
    with c2: kpi("Day-Only Users", fmt_num(n_day))
    night_row = profile[profile["user_type"] == "Night User"]
    day_row   = profile[profile["user_type"] == "Day-Only User"]
    if not night_row.empty and not day_row.empty:
        with c3: kpi("Night User Avg GMV", fmt_inr(night_row["avg_gmv"].values[0], 0))
        with c4: kpi("Day-Only Avg GMV",   fmt_inr(day_row["avg_gmv"].values[0], 0))

    st.markdown("---")

    # ── Pre/post day-order rate ───────────────────────────────────────────────
    st.markdown("### Pre/Post Day-Order Rate (Customers Active Before Launch)")
    def_box(
        "Customers who were active before launch are compared to themselves. "
        "Pre = 8 weeks before launch. Post = 8 weeks after launch. "
        "Separates night users from day-only users to show differential change."
    )

    pre_agg = pre.groupby("customer_id")["order_id"].count().reset_index(name="pre_orders")
    post_day = since[~since["is_night"]].groupby("customer_id")["order_id"].count().reset_index(name="post_day_orders")

    active_pre = pre_agg[pre_agg["pre_orders"] > 0].copy()
    active_pre["user_type"] = active_pre["customer_id"].apply(
        lambda c: "Night User" if c in night_customers else "Day-Only User"
    )
    active_pre = active_pre.merge(post_day, on="customer_id", how="left")
    active_pre["post_day_orders"] = active_pre["post_day_orders"].fillna(0)
    active_pre["pre_rate"]  = active_pre["pre_orders"]       / 8.0
    active_pre["post_rate"] = active_pre["post_day_orders"]  / 8.0

    pp = active_pre.groupby("user_type").agg(
        n          = ("customer_id",    "count"),
        pre_rate   = ("pre_rate",       "mean"),
        post_rate  = ("post_rate",      "mean"),
    ).reset_index()
    pp["change"]     = pp["post_rate"] - pp["pre_rate"]
    pp["change_pct"] = (pp["post_rate"] / pp["pre_rate"] - 1) * 100

    col_a, col_b = st.columns(2)
    with col_a:
        fig_pp = go.Figure()
        for _, row in pp.iterrows():
            color = NIGHT_COL if row["user_type"] == "Night User" else DAY_COL
            fig_pp.add_trace(go.Bar(
                name=row["user_type"],
                x=["Pre-Launch", "Post-Launch"],
                y=[row["pre_rate"], row["post_rate"]],
                marker_color=color,
                text=[f"{row['pre_rate']:.2f}", f"{row['post_rate']:.2f}"],
                textposition="outside",
            ))
        fig_pp.update_layout(**base_layout(
            title="Day Orders per Week: Pre vs Post Launch",
            yaxis_title="Day Orders / Week",
            barmode="group",
        ))
        st.plotly_chart(fig_pp, use_container_width=True)

    with col_b:
        fig_chg = px.bar(
            pp, x="user_type", y="change_pct",
            color="user_type",
            color_discrete_map={"Night User": NIGHT_COL, "Day-Only User": DAY_COL},
            title="% Change in Day-Order Rate (Post vs Pre Launch)",
            labels={"change_pct": "Change (%)", "user_type": ""},
            text=pp["change_pct"].apply(lambda v: f"{v:+.1f}%"),
        )
        fig_chg.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig_chg.update_traces(textposition="outside")
        fig_chg.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig_chg, use_container_width=True)

    st.markdown("---")

    # ── Matched quintile comparison ───────────────────────────────────────────
    st.markdown("### Matched Quintile Comparison")
    def_box(
        "Night users and day-only users are matched on pre-launch order frequency quintile. "
        "Within each quintile, post-launch day-order rates are compared. "
        "This controls for the confound that night users may simply be more engaged overall."
    )

    active_pre["pre_quintile"] = pd.qcut(
        active_pre["pre_orders"], q=5, labels=False, duplicates="drop"
    )

    rows = []
    for q, grp in active_pre.groupby("pre_quintile"):
        night = grp[grp["user_type"] == "Night User"]
        day   = grp[grp["user_type"] == "Day-Only User"]
        if len(night) < 5 or len(day) < 5:
            continue
        rows.append({
            "Quintile":              f"Q{int(q)+1}",
            "Pre-Launch Range":      f"{grp['pre_orders'].min():.0f}–{grp['pre_orders'].max():.0f}",
            "Night Users":           len(night),
            "Day-Only Users":        len(day),
            "Night Post Day Rate":   round(night["post_rate"].mean(), 2),
            "Day-Only Post Day Rate":round(day["post_rate"].mean(), 2),
            "Difference":            round(night["post_rate"].mean() - day["post_rate"].mean(), 2),
        })

    if rows:
        matched_df = pd.DataFrame(rows)
        fig_match = go.Figure()
        fig_match.add_trace(go.Bar(
            name="Night Users", x=matched_df["Quintile"],
            y=matched_df["Night Post Day Rate"],
            marker_color=NIGHT_COL,
            text=matched_df["Night Post Day Rate"].apply(lambda v: f"{v:.2f}"),
            textposition="outside",
        ))
        fig_match.add_trace(go.Bar(
            name="Day-Only Users", x=matched_df["Quintile"],
            y=matched_df["Day-Only Post Day Rate"],
            marker_color=DAY_COL,
            text=matched_df["Day-Only Post Day Rate"].apply(lambda v: f"{v:.2f}"),
            textposition="outside",
        ))
        fig_match.update_layout(**base_layout(
            title="Post-Launch Day Orders/Week by Pre-Launch Frequency Quintile",
            xaxis_title="Pre-Launch Frequency Quintile",
            yaxis_title="Post-Launch Day Orders / Week",
            barmode="group",
        ))
        st.plotly_chart(fig_match, use_container_width=True)

        with st.expander("Matched comparison table"):
            st.dataframe(matched_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    # ── Customer value over time ──────────────────────────────────────────────
    st.markdown("### Customer Value Over Time (Weeks Since First Order)")
    def_box(
        "Cumulative GMV per customer by weeks since their first post-launch order. "
        "Shows whether night users become more valuable over time."
    )

    first_order = since.groupby("customer_id")["created_at_ist"].min().reset_index()
    first_order.columns = ["customer_id", "first_order_date"]
    since2 = since.merge(first_order, on="customer_id")
    since2["week_since_first"] = ((since2["created_at_ist"] - since2["first_order_date"]).dt.days // 7).clip(lower=0)

    weekly_val = since2.groupby(["user_type", "week_since_first"]).agg(
        customers = ("customer_id", "nunique"),
        total_gmv = ("gmv",         "sum"),
    ).reset_index()
    weekly_val["avg_gmv"] = (weekly_val["total_gmv"] / weekly_val["customers"]).round(2)
    weekly_val = weekly_val[weekly_val["week_since_first"] <= 7]

    fig_val = px.line(
        weekly_val, x="week_since_first", y="avg_gmv", color="user_type",
        color_discrete_map={"Night User": NIGHT_COL, "Day-Only User": DAY_COL},
        markers=True,
        title="Avg Cumulative GMV per Customer by Week Since First Order",
        labels={"week_since_first": "Weeks Since First Order", "avg_gmv": "Avg GMV (₹)", "user_type": ""},
    )
    fig_val.update_layout(**base_layout())
    st.plotly_chart(fig_val, use_container_width=True)

    st.markdown("---")

    # ── Profile comparison ────────────────────────────────────────────────────
    st.markdown("### Night User vs Day-Only User Profile")

    profile2 = since.groupby("user_type").agg(
        n_customers      = ("customer_id",            "nunique"),
        avg_total_orders = ("order_id",               lambda x: x.count() / x.nunique()),
        avg_gmv          = ("gmv",                    "mean"),
        avg_cm           = ("contribution_margin",    "mean"),
        median_gmv       = ("gmv",                    "median"),
    ).round(2).reset_index()

    col_c, col_d = st.columns(2)
    with col_c:
        fig_prof = px.bar(
            profile2.melt(id_vars="user_type", value_vars=["avg_gmv", "avg_cm"]),
            x="variable", y="value", color="user_type",
            barmode="group",
            color_discrete_map={"Night User": NIGHT_COL, "Day-Only User": DAY_COL},
            title="Avg GMV and CM per Order by User Type",
            labels={"variable": "Metric", "value": "₹", "user_type": ""},
        )
        fig_prof.update_layout(**base_layout())
        st.plotly_chart(fig_prof, use_container_width=True)

    with col_d:
        st.dataframe(
            profile2.rename(columns={
                "user_type": "User Type",
                "n_customers": "Customers",
                "avg_total_orders": "Avg Orders",
                "avg_gmv": "Avg GMV (₹)",
                "avg_cm": "Avg CM (₹)",
                "median_gmv": "Median GMV (₹)",
            }),
            use_container_width=True, hide_index=True,
        )

    def_box(
        "⚠️ Interpretation note: Night users show higher average GMV and order frequency. "
        "However, this is a descriptive association — night users are self-selected and likely "
        "more engaged overall. The matched quintile analysis above provides a more controlled comparison."
    )
