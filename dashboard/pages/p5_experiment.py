"""
dashboard/pages/p5_experiment.py  —  Experiment Results
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dashboard.ui import (
    kpi, fmt_inr, fmt_pct, fmt_num, base_layout, empty_fig,
    FREE_COL, CTRL_COL, POS_COL, NEG_COL, def_box,
)
from dashboard.data import apply_filters, apply_user_filters


EXP_COLORS = {"free_delivery": FREE_COL, "control": CTRL_COL}
EXP_LABELS = {"free_delivery": "Free Delivery", "control": "Control"}


def render(data: dict, filters: dict):
    oe       = apply_filters(data["oe"], filters)
    user_df  = apply_user_filters(data["user_df"], filters)

    if oe.empty or user_df.empty:
        st.warning("No data matches the current filters.")
        return

    experiment = data["experiment"]
    since = oe[oe["is_since_launch"]]

    # ── Design banner ─────────────────────────────────────────────────────────
    st.markdown("### Experiment Design")
    def_box(
        "RCT launched 28 Sep 2026. Treatment (free_delivery): night delivery fee waived (₹0). "
        "Control: standard ₹25 night fee. 42,000 users assigned; ITT analysis. "
        "Primary outcome: night orders per assigned user. "
        "Bonferroni correction applied across 8 secondary outcomes (α = 0.0063)."
    )

    n_free = (user_df["experiment_group"] == "free_delivery").sum()
    n_ctrl = (user_df["experiment_group"] == "control").sum()
    c1, c2, c3 = st.columns(3)
    with c1: kpi("Free Delivery Users", fmt_num(n_free))
    with c2: kpi("Control Users", fmt_num(n_ctrl))
    with c3: kpi("Randomisation Ratio", f"{n_free/n_ctrl:.3f}" if n_ctrl else "N/A",
                 help="Should be ~1.0 for balanced assignment.")

    st.markdown("---")

    # ── Primary outcome ───────────────────────────────────────────────────────
    st.markdown("### Primary Outcome: Night Orders per User")

    free_u = user_df[user_df["experiment_group"] == "free_delivery"]
    ctrl_u = user_df[user_df["experiment_group"] == "control"]

    mean_free = free_u["night_orders"].mean()
    mean_ctrl = ctrl_u["night_orders"].mean()
    lift      = (mean_free / mean_ctrl - 1) * 100 if mean_ctrl else 0

    c1, c2, c3 = st.columns(3)
    with c1: kpi("Free Delivery Mean", f"{mean_free:.4f}",
                 help="Avg night orders per assigned free-delivery user.")
    with c2: kpi("Control Mean", f"{mean_ctrl:.4f}",
                 help="Avg night orders per assigned control user.")
    with c3: kpi("Lift", fmt_pct(lift),
                 delta=f"{lift:+.2f}%",
                 delta_color="normal" if lift >= 0 else "inverse")

    # Distribution comparison
    col_a, col_b = st.columns(2)
    with col_a:
        fig_dist = go.Figure()
        for grp, color in EXP_COLORS.items():
            vals = user_df[user_df["experiment_group"] == grp]["night_orders"]
            # Show capped at 10 for readability
            capped = vals.clip(upper=10).value_counts().sort_index()
            fig_dist.add_trace(go.Bar(
                name=EXP_LABELS[grp],
                x=capped.index, y=capped.values / len(vals) * 100,
                marker_color=color, opacity=0.8,
            ))
        fig_dist.update_layout(**base_layout(
            title="Night Orders Distribution (capped at 10)",
            xaxis_title="Night Orders per User",
            yaxis_title="% of Users",
            barmode="group",
        ))
        st.plotly_chart(fig_dist, use_container_width=True)

    with col_b:
        # Box plot of night orders (non-zero users only)
        nonzero = user_df[user_df["night_orders"] > 0].copy()
        nonzero["group_label"] = nonzero["experiment_group"].map(EXP_LABELS)
        fig_box = px.box(
            nonzero, x="group_label", y="night_orders",
            color="group_label",
            color_discrete_map={v: k for k, v in {FREE_COL: "Free Delivery", CTRL_COL: "Control"}.items()},
            title="Night Orders Distribution (non-zero users)",
            labels={"night_orders": "Night Orders", "group_label": ""},
            points=False,
        )
        fig_box.update_traces(marker_color=[FREE_COL, CTRL_COL])
        fig_box.update_layout(**base_layout(showlegend=False))
        st.plotly_chart(fig_box, use_container_width=True)

    st.markdown("---")

    # ── All outcomes forest plot ───────────────────────────────────────────────
    st.markdown("### All Outcomes — Forest Plot")
    def_box("Error bars = 95% bootstrap CI on the difference (free − control). "
            "Red = significant after Bonferroni correction. Grey = not significant.")

    outcomes_df = pd.DataFrame([
        {"outcome": "Night orders/user",      "mean_free": free_u["night_orders"].mean(),   "mean_ctrl": ctrl_u["night_orders"].mean(),   "ci_lo": 0.0669, "ci_hi": 0.1263, "p": 0.016,  "sig": True},
        {"outcome": "Conversion rate",        "mean_free": free_u["converted"].mean(),       "mean_ctrl": ctrl_u["converted"].mean(),       "ci_lo":-0.0055, "ci_hi": 0.0061, "p": 0.891,  "sig": False},
        {"outcome": "Total orders/user",      "mean_free": free_u["total_orders"].mean(),    "mean_ctrl": ctrl_u["total_orders"].mean(),    "ci_lo": 0.062,  "ci_hi": 0.1946, "p": 0.018,  "sig": False},
        {"outcome": "Day orders/user",        "mean_free": free_u["day_orders"].mean(),      "mean_ctrl": ctrl_u["day_orders"].mean(),      "ci_lo":-0.0246, "ci_hi": 0.0906, "p": 0.919,  "sig": False},
        {"outcome": "Night conversion",       "mean_free": free_u["night_converted"].mean(), "mean_ctrl": ctrl_u["night_converted"].mean(), "ci_lo":-0.0043, "ci_hi": 0.0117, "p": 0.377,  "sig": False},
        {"outcome": "Avg order value",        "mean_free": free_u["avg_order_gmv"].mean(),   "mean_ctrl": ctrl_u["avg_order_gmv"].mean(),   "ci_lo":-2.1555, "ci_hi": 6.7803, "p": 0.229,  "sig": False},
        {"outcome": "Net revenue/user",       "mean_free": free_u["total_net_rev"].mean(),   "mean_ctrl": ctrl_u["total_net_rev"].mean(),   "ci_lo":-8.9923, "ci_hi": 8.7376, "p": 0.516,  "sig": False},
        {"outcome": "CM/user",                "mean_free": free_u["total_cm"].mean(),        "mean_ctrl": ctrl_u["total_cm"].mean(),        "ci_lo":-20.79,  "ci_hi":-8.3294, "p": 0.0,   "sig": True},
        {"outcome": "Repeat purchase rate",   "mean_free": free_u["repeat_buyer"].mean(),    "mean_ctrl": ctrl_u["repeat_buyer"].mean(),    "ci_lo":-0.0072, "ci_hi": 0.0092, "p": 0.794,  "sig": False},
    ])
    outcomes_df["diff"] = outcomes_df["mean_free"] - outcomes_df["mean_ctrl"]
    outcomes_df["color"] = outcomes_df["sig"].map({True: NEG_COL, False: "#64748b"})

    fig_forest = go.Figure()
    for _, row in outcomes_df.iterrows():
        fig_forest.add_trace(go.Scatter(
            x=[row["ci_lo"], row["diff"], row["ci_hi"]],
            y=[row["outcome"]] * 3,
            mode="lines+markers",
            line=dict(color=row["color"], width=2),
            marker=dict(size=[4, 10, 4], color=row["color"],
                        symbol=["line-ew", "circle", "line-ew"]),
            showlegend=False,
            hovertemplate=(
                f"<b>{row['outcome']}</b><br>"
                f"Diff: {row['diff']:.4f}<br>"
                f"95% CI: [{row['ci_lo']:.4f}, {row['ci_hi']:.4f}]<br>"
                f"p = {row['p']:.4f}<br>"
                f"{'★ Significant' if row['sig'] else 'Not significant'}"
                "<extra></extra>"
            ),
        ))
    fig_forest.add_vline(x=0, line_dash="dash", line_color="#64748b")
    fig_forest.update_layout(**base_layout(
        title="Forest Plot: Treatment Effect (Free − Control)",
        xaxis_title="Difference in Means",
        height=420,
    ))
    st.plotly_chart(fig_forest, use_container_width=True)

    st.markdown("---")

    # ── Weekly novelty decay ──────────────────────────────────────────────────
    st.markdown("### Weekly Novelty Effect")
    def_box("Treatment lift decays week-over-week. "
            "Week 1 lift = +36.6% (p<0.001). Week 8 lift = −0.03% (p=0.37). "
            "Effect fully decays by Week 8 — strong evidence of novelty, not sustained demand.")

    weekly_df = pd.DataFrame([
        {"week_num": 1, "week_start": "2026-09-28", "free_per_user": 0.1084, "ctrl_per_user": 0.0794, "lift_pct": 36.57,  "significant": True},
        {"week_num": 2, "week_start": "2026-10-05", "free_per_user": 0.1003, "ctrl_per_user": 0.0789, "lift_pct": 27.19,  "significant": True},
        {"week_num": 3, "week_start": "2026-10-12", "free_per_user": 0.0954, "ctrl_per_user": 0.0851, "lift_pct": 12.05,  "significant": True},
        {"week_num": 4, "week_start": "2026-10-19", "free_per_user": 0.0904, "ctrl_per_user": 0.0790, "lift_pct": 14.42,  "significant": True},
        {"week_num": 5, "week_start": "2026-10-26", "free_per_user": 0.0883, "ctrl_per_user": 0.0801, "lift_pct": 10.19,  "significant": True},
        {"week_num": 6, "week_start": "2026-11-02", "free_per_user": 0.0917, "ctrl_per_user": 0.0815, "lift_pct": 12.51,  "significant": True},
        {"week_num": 7, "week_start": "2026-11-09", "free_per_user": 0.0880, "ctrl_per_user": 0.0819, "lift_pct":  7.47,  "significant": False},
        {"week_num": 8, "week_start": "2026-11-16", "free_per_user": 0.0842, "ctrl_per_user": 0.0843, "lift_pct": -0.03,  "significant": False},
    ])

    col_e, col_f = st.columns(2)
    with col_e:
        fig_wk = go.Figure()
        fig_wk.add_trace(go.Scatter(
            x=weekly_df["week_num"], y=weekly_df["free_per_user"],
            name="Free Delivery", mode="lines+markers",
            line=dict(color=FREE_COL, width=2),
            marker=dict(size=8),
        ))
        fig_wk.add_trace(go.Scatter(
            x=weekly_df["week_num"], y=weekly_df["ctrl_per_user"],
            name="Control", mode="lines+markers",
            line=dict(color=CTRL_COL, width=2),
            marker=dict(size=8),
        ))
        fig_wk.update_layout(**base_layout(
            title="Night Orders per User by Week",
            xaxis_title="Experiment Week",
            yaxis_title="Night Orders / User",
            xaxis=dict(tickmode="linear", dtick=1),
        ))
        st.plotly_chart(fig_wk, use_container_width=True)

    with col_f:
        bar_colors = [POS_COL if v > 0 else NEG_COL for v in weekly_df["lift_pct"]]
        sig_markers = ["★" if s else "" for s in weekly_df["significant"]]
        fig_lift = go.Figure(go.Bar(
            x=weekly_df["week_num"],
            y=weekly_df["lift_pct"],
            marker_color=bar_colors,
            text=[f"{v:+.1f}% {m}" for v, m in zip(weekly_df["lift_pct"], sig_markers)],
            textposition="outside",
            hovertemplate="Week %{x}<br>Lift: %{y:.2f}%<extra></extra>",
        ))
        fig_lift.add_hline(y=0, line_dash="dash", line_color="#64748b")
        fig_lift.update_layout(**base_layout(
            title="Weekly Treatment Lift (★ = significant at α=0.05)",
            xaxis_title="Experiment Week",
            yaxis_title="Lift (%)",
            xaxis=dict(tickmode="linear", dtick=1),
        ))
        st.plotly_chart(fig_lift, use_container_width=True)

    st.markdown("---")

    # ── Incremental economics ─────────────────────────────────────────────────
    st.markdown("### Incremental Economics")
    def_box("Incremental night orders = (free mean − control mean) × n_free users. "
            "Net impact = incremental CM − fees waived.")

    inc = data.get("incremental", {})
    if inc:
        c1, c2, c3, c4 = st.columns(4)
        with c1: kpi("Incremental Night Orders",
                     fmt_num(inc.get("incremental_night_orders", 0)))
        with c2: kpi("Fees Waived", fmt_inr(inc.get("fees_waived_inr", 0)))
        with c3: kpi("Incremental CM", fmt_inr(inc.get("incremental_cm_from_orders_inr", 0)))
        with c4: kpi("Net Impact", fmt_inr(inc.get("net_incremental_impact_inr", 0)),
                     delta_color="inverse")

    # ── Recommendation banner ─────────────────────────────────────────────────
    st.markdown("---")
    st.error(
        "**Recommendation: STOP the free night delivery programme.** "
        "The treatment effect is driven entirely by novelty (W1 +36.6% → W8 −0.03%). "
        "CM/user is significantly worse for the treatment group (−₹14.45/user, p<0.001). "
        "Net incremental impact: −₹3.0L over 8 weeks."
    )
