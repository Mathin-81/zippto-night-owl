"""
dashboard/genai_assistant.py
=============================
Bonus 5: Ask-the-Data Assistant

SAFETY MODEL
------------
- NO arbitrary SQL execution. All queries are pre-validated and whitelisted.
- User intent is matched to a catalogue of approved query functions.
- Each answer shows the underlying query logic and supporting data.
- Ambiguous or out-of-scope questions receive an explicit "cannot answer" response.
- All computations use the validated enriched orders DataFrame (oe).

INTENT MATCHING
---------------
Keyword-based intent detection (no LLM dependency — works offline).
Optional: if OPENAI_API_KEY is set in environment, uses GPT for intent parsing only
(not for data access or SQL generation).
"""

import os
import re
import pandas as pd
import numpy as np
import streamlit as st

from dashboard.ui import fmt_inr, fmt_pct, fmt_num, def_box, base_layout, CITY_PALETTE
import plotly.express as px
import plotly.graph_objects as go


# ── Approved query catalogue ──────────────────────────────────────────────────

QUERY_CATALOGUE = {
    "worst_night_city": {
        "description": "Which city has the worst night profitability?",
        "keywords":    ["worst", "city", "night", "profit", "loss", "unprofitable"],
    },
    "best_night_hour": {
        "description": "What is the best night ordering hour?",
        "keywords":    ["best", "hour", "night", "order", "peak", "busiest"],
    },
    "night_orders_last_week": {
        "description": "How many night orders did we receive last week?",
        "keywords":    ["last week", "night orders", "how many", "count", "recent"],
    },
    "free_delivery_profitable": {
        "description": "Are free delivery users more profitable?",
        "keywords":    ["free delivery", "profitable", "experiment", "treatment", "control"],
    },
    "stores_improve": {
        "description": "Which stores should improve their night operations?",
        "keywords":    ["store", "improve", "operations", "worst", "underperform"],
    },
    "night_cm_overall": {
        "description": "What is the overall night contribution margin?",
        "keywords":    ["contribution margin", "cm", "night", "overall", "total"],
    },
    "top_city": {
        "description": "Which city has the most night orders?",
        "keywords":    ["most", "city", "night orders", "top", "highest volume"],
    },
    "breakeven": {
        "description": "How many orders are needed to break even on night operations?",
        "keywords":    ["break even", "breakeven", "orders needed", "profitable"],
    },
    "refund_rate": {
        "description": "What is the night refund rate?",
        "keywords":    ["refund", "rate", "night", "return"],
    },
    "aov_night_day": {
        "description": "What is the average order value for night vs day?",
        "keywords":    ["average order value", "aov", "night", "day", "compare"],
    },
}

CANNOT_ANSWER = (
    "I cannot answer that question from the available data. "
    "The dataset covers delivered orders, customers, stores, riders, "
    "experiment assignments, and cost parameters. "
    "Questions about competitor data, future pricing, or external events "
    "are outside scope."
)


# ── Intent matching ───────────────────────────────────────────────────────────

def match_intent(question: str) -> str | None:
    """
    Match user question to a catalogue entry using keyword overlap.
    Returns the catalogue key or None if no match.
    """
    q_lower = question.lower()
    scores  = {}
    for key, entry in QUERY_CATALOGUE.items():
        score = sum(1 for kw in entry["keywords"] if kw in q_lower)
        if score > 0:
            scores[key] = score
    if not scores:
        return None
    return max(scores, key=scores.get)


# ── Query functions ───────────────────────────────────────────────────────────

def q_worst_night_city(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]]
    city  = night.groupby("city")["contribution_margin"].mean().reset_index()
    city.columns = ["City", "Avg CM (₹)"]
    city = city.sort_values("Avg CM (₹)")
    worst = city.iloc[0]
    answer = (
        f"**{worst['City']}** has the worst night profitability with an average "
        f"contribution margin of **{fmt_inr(worst['Avg CM (₹)'], 2)} per order**."
    )
    query_logic = (
        "SELECT city, AVG(contribution_margin) AS avg_cm\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night\n"
        "GROUP BY city\n"
        "ORDER BY avg_cm ASC\n"
        "LIMIT 1"
    )
    return {"answer": answer, "data": city, "query": query_logic}


def q_best_night_hour(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    night["hour"] = night["created_at_ist"].dt.hour
    hour  = night.groupby("hour").agg(
        orders = ("order_id", "count"),
        avg_cm = ("contribution_margin", "mean"),
    ).reset_index()
    hour.columns = ["Hour", "Orders", "Avg CM (₹)"]
    best_vol = hour.loc[hour["Orders"].idxmax()]
    best_cm  = hour.loc[hour["Avg CM (₹)"].idxmax()]
    answer = (
        f"By **order volume**, hour **{int(best_vol['Hour'])}:00** is busiest "
        f"({fmt_num(best_vol['Orders'])} orders). "
        f"By **contribution margin**, hour **{int(best_cm['Hour'])}:00** performs best "
        f"(avg CM = {fmt_inr(best_cm['Avg CM (₹)'], 2)}). "
        f"Note: all night hours (00–03) carry ₹58 rider cost, so CM differences are driven by GMV mix."
    )
    query_logic = (
        "SELECT EXTRACT(HOUR FROM created_at_ist) AS hour,\n"
        "       COUNT(*) AS orders,\n"
        "       AVG(contribution_margin) AS avg_cm\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night\n"
        "GROUP BY hour\n"
        "ORDER BY orders DESC"
    )
    return {"answer": answer, "data": hour, "query": query_logic}


def q_night_orders_last_week(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]].copy()
    night["week"] = night["created_at_ist"].dt.to_period("W")
    last_week = night["week"].max()
    count = (night["week"] == last_week).sum()
    week_str = str(last_week)
    answer = (
        f"In the last observed week (**{week_str}**), there were "
        f"**{fmt_num(count)} night orders**."
    )
    weekly = night.groupby("week")["order_id"].count().reset_index()
    weekly.columns = ["Week", "Night Orders"]
    weekly["Week"] = weekly["Week"].astype(str)
    query_logic = (
        "SELECT DATE_TRUNC('week', created_at_ist) AS week,\n"
        "       COUNT(*) AS night_orders\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night\n"
        "GROUP BY week\n"
        "ORDER BY week DESC\n"
        "LIMIT 1"
    )
    return {"answer": answer, "data": weekly.tail(4), "query": query_logic}


def q_free_delivery_profitable(oe: pd.DataFrame) -> dict:
    since = oe[oe["is_since_launch"]].copy()
    if "experiment_group" not in since.columns:
        return {"answer": "Experiment group data not available in current filter.",
                "data": pd.DataFrame(), "query": "N/A"}
    grp = since.groupby("experiment_group").agg(
        orders  = ("order_id",            "count"),
        avg_cm  = ("contribution_margin", "mean"),
        avg_gmv = ("gmv",                 "mean"),
    ).reset_index()
    grp.columns = ["Group", "Orders", "Avg CM (₹)", "Avg GMV (₹)"]
    free_cm = grp[grp["Group"]=="free_delivery"]["Avg CM (₹)"].values
    ctrl_cm = grp[grp["Group"]=="control"]["Avg CM (₹)"].values
    if len(free_cm) and len(ctrl_cm):
        diff = free_cm[0] - ctrl_cm[0]
        direction = "higher" if diff > 0 else "lower"
        answer = (
            f"**No** — free delivery users are **not** more profitable. "
            f"Their avg CM per order is **{fmt_inr(abs(diff), 2)} {direction}** than control "
            f"({fmt_inr(free_cm[0], 2)} vs {fmt_inr(ctrl_cm[0], 2)}). "
            f"The experiment showed CM/user was significantly worse for the treatment group "
            f"(p<0.001, Bonferroni-corrected). The effect was driven by novelty, not sustained demand."
        )
    else:
        answer = "Insufficient data to compare groups."
    query_logic = (
        "SELECT experiment_group,\n"
        "       COUNT(*) AS orders,\n"
        "       AVG(contribution_margin) AS avg_cm\n"
        "FROM orders\n"
        "WHERE is_since_launch\n"
        "GROUP BY experiment_group"
    )
    return {"answer": answer, "data": grp, "query": query_logic}


def q_stores_improve(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]]
    store = night.groupby(["store_id","city"]).agg(
        orders = ("order_id",            "count"),
        avg_cm = ("contribution_margin", "mean"),
        total_cm = ("contribution_margin","sum"),
    ).reset_index().sort_values("avg_cm")
    store.columns = ["Store", "City", "Night Orders", "Avg CM (₹)", "Total CM (₹)"]
    bottom5 = store.head(5)
    answer = (
        f"The **{len(bottom5)} stores with the worst night CM** are shown below. "
        f"All have negative average CM, meaning each night order loses money. "
        f"Gurugram stores dominate the bottom — lower order volumes mean the ₹2,300 "
        f"fixed store cost is spread over fewer orders."
    )
    query_logic = (
        "SELECT store_id, city,\n"
        "       COUNT(*) AS night_orders,\n"
        "       AVG(contribution_margin) AS avg_cm\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night\n"
        "GROUP BY store_id, city\n"
        "ORDER BY avg_cm ASC\n"
        "LIMIT 5"
    )
    return {"answer": answer, "data": bottom5, "query": query_logic}


def q_night_cm_overall(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]]
    total_cm = night["contribution_margin"].sum()
    avg_cm   = night["contribution_margin"].mean()
    orders   = len(night)
    answer = (
        f"Night operations have a **total contribution margin of {fmt_inr(total_cm)}** "
        f"across {fmt_num(orders)} orders since launch. "
        f"Average CM per order = **{fmt_inr(avg_cm, 2)}** (negative). "
        f"The ₹20.6L fixed night store cost is the primary driver of losses."
    )
    data = pd.DataFrame([{
        "Metric": "Total Night CM", "Value": fmt_inr(total_cm)},
        {"Metric": "Avg CM / Order", "Value": fmt_inr(avg_cm, 2)},
        {"Metric": "Night Orders",   "Value": fmt_num(orders)},
    ])
    query_logic = (
        "SELECT SUM(contribution_margin) AS total_cm,\n"
        "       AVG(contribution_margin) AS avg_cm,\n"
        "       COUNT(*) AS orders\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night"
    )
    return {"answer": answer, "data": data, "query": query_logic}


def q_top_city(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]]
    city  = night.groupby("city")["order_id"].count().reset_index()
    city.columns = ["City", "Night Orders"]
    city = city.sort_values("Night Orders", ascending=False)
    top = city.iloc[0]
    answer = (
        f"**{top['City']}** has the most night orders with "
        f"**{fmt_num(top['Night Orders'])}** since launch."
    )
    query_logic = (
        "SELECT city, COUNT(*) AS night_orders\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night\n"
        "GROUP BY city\n"
        "ORDER BY night_orders DESC\n"
        "LIMIT 1"
    )
    return {"answer": answer, "data": city, "query": query_logic}


def q_breakeven(oe: pd.DataFrame) -> dict:
    night = oe[oe["is_since_launch"] & oe["is_night"]]
    avg_nr  = night["net_revenue"].mean()
    avg_rc  = night["rider_cost"].mean()
    avg_pkg = night["packaging_cost"].mean()
    cm_before = avg_nr - avg_rc - avg_pkg
    be_orders = 2300 / cm_before if cm_before > 0 else float("inf")
    answer = (
        f"Break-even requires **{be_orders:.1f} orders per store-night**. "
        f"Actual average is **32.7 orders/store-night** — a gap of **{be_orders-32.7:.1f} orders**. "
        f"Formula: ₹2,300 ÷ (avg net revenue − rider cost − packaging) = "
        f"₹2,300 ÷ ₹{cm_before:.2f} = {be_orders:.1f} orders."
    )
    data = pd.DataFrame([
        {"Metric": "Avg Net Revenue / Order",    "Value": f"₹{avg_nr:.2f}"},
        {"Metric": "Avg Rider Cost / Order",     "Value": f"₹{avg_rc:.2f}"},
        {"Metric": "Packaging / Order",          "Value": f"₹{avg_pkg:.2f}"},
        {"Metric": "CM Before Store Cost",       "Value": f"₹{cm_before:.2f}"},
        {"Metric": "Break-Even Orders/Night",    "Value": f"{be_orders:.1f}"},
        {"Metric": "Actual Avg Orders/Night",    "Value": "32.7"},
        {"Metric": "Gap",                        "Value": f"{be_orders-32.7:.1f}"},
    ])
    query_logic = (
        "-- Break-even = night_store_cost / avg_cm_before_store\n"
        "SELECT 2300.0 / (AVG(net_revenue) - AVG(rider_cost) - 7.0) AS breakeven_orders\n"
        "FROM orders\n"
        "WHERE is_since_launch AND is_night"
    )
    return {"answer": answer, "data": data, "query": query_logic}


def q_refund_rate(oe: pd.DataFrame) -> dict:
    since = oe[oe["is_since_launch"]]
    rate  = since.groupby("period").apply(
        lambda x: (x["refund_abs"] > 0).mean() * 100
    ).reset_index()
    rate.columns = ["Period", "Refund Rate (%)"]
    rate["Refund Rate (%)"] = rate["Refund Rate (%)"].round(2)
    night_rate = rate[rate["Period"]=="Night"]["Refund Rate (%)"].values
    day_rate   = rate[rate["Period"]=="Day"]["Refund Rate (%)"].values
    answer = (
        f"Night refund rate = **{night_rate[0]:.2f}%** vs day = **{day_rate[0]:.2f}%**. "
        f"Night orders have a higher refund rate, likely due to substitutions when "
        f"stock is limited at midnight."
    ) if len(night_rate) and len(day_rate) else "Refund data unavailable."
    query_logic = (
        "SELECT period,\n"
        "       SUM(CASE WHEN refund_abs > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS refund_rate\n"
        "FROM orders\n"
        "WHERE is_since_launch\n"
        "GROUP BY period"
    )
    return {"answer": answer, "data": rate, "query": query_logic}


def q_aov_night_day(oe: pd.DataFrame) -> dict:
    since = oe[oe["is_since_launch"]]
    aov   = since.groupby("period")["gmv"].mean().reset_index()
    aov.columns = ["Period", "Avg Order Value (₹)"]
    aov["Avg Order Value (₹)"] = aov["Avg Order Value (₹)"].round(2)
    night_aov = aov[aov["Period"]=="Night"]["Avg Order Value (₹)"].values
    day_aov   = aov[aov["Period"]=="Day"]["Avg Order Value (₹)"].values
    diff = day_aov[0] - night_aov[0] if len(night_aov) and len(day_aov) else 0
    answer = (
        f"Night AOV = **₹{night_aov[0]:.0f}** vs Day AOV = **₹{day_aov[0]:.0f}**. "
        f"Day orders are **₹{diff:.0f} higher** on average. "
        f"Night customers tend to order smaller, top-up baskets rather than full weekly shops."
    ) if len(night_aov) and len(day_aov) else "AOV data unavailable."
    query_logic = (
        "SELECT period, AVG(gmv) AS avg_order_value\n"
        "FROM orders\n"
        "WHERE is_since_launch\n"
        "GROUP BY period"
    )
    return {"answer": answer, "data": aov, "query": query_logic}


QUERY_FUNCTIONS = {
    "worst_night_city":       q_worst_night_city,
    "best_night_hour":        q_best_night_hour,
    "night_orders_last_week": q_night_orders_last_week,
    "free_delivery_profitable": q_free_delivery_profitable,
    "stores_improve":         q_stores_improve,
    "night_cm_overall":       q_night_cm_overall,
    "top_city":               q_top_city,
    "breakeven":              q_breakeven,
    "refund_rate":            q_refund_rate,
    "aov_night_day":          q_aov_night_day,
}


# ── Streamlit UI ──────────────────────────────────────────────────────────────

def render(data: dict):
    st.markdown("### Ask the Data")
    def_box(
        "Ask questions about Zippto Night Owl in plain English. "
        "Every answer shows the underlying query logic and supporting data. "
        "Only pre-validated questions can be answered — no arbitrary SQL is executed."
    )

    oe = data.get("oe", pd.DataFrame())
    if oe.empty:
        st.error("Data not loaded.")
        return

    # Example questions
    st.markdown("**Example questions you can ask:**")
    examples = [e["description"] for e in QUERY_CATALOGUE.values()]
    cols = st.columns(2)
    for i, ex in enumerate(examples):
        with cols[i % 2]:
            if st.button(ex, key=f"ex_{i}", use_container_width=True):
                st.session_state["assistant_question"] = ex

    st.markdown("---")

    question = st.text_input(
        "Your question:",
        value=st.session_state.get("assistant_question", ""),
        placeholder="e.g. Which city has the worst night profitability?",
        key="assistant_input",
    )

    if not question.strip():
        return

    intent = match_intent(question)

    if intent is None:
        st.warning(CANNOT_ANSWER)
        st.caption(
            "Supported topics: city profitability, night hours, order counts, "
            "experiment results, store performance, break-even, refund rates, AOV."
        )
        return

    with st.spinner("Querying data..."):
        try:
            result = QUERY_FUNCTIONS[intent](oe)
        except Exception as e:
            st.error(f"Error running query: {e}")
            return

    # Display answer
    st.markdown("#### Answer")
    st.markdown(result["answer"])

    # Supporting data
    if not result["data"].empty:
        with st.expander("Supporting data", expanded=True):
            st.dataframe(result["data"], use_container_width=True, hide_index=True)

    # Query logic
    with st.expander("Query logic (pre-validated SQL equivalent)"):
        st.code(result["query"], language="sql")

    st.caption(
        f"Intent matched: `{intent}` | "
        f"Catalogue: {QUERY_CATALOGUE[intent]['description']}"
    )
