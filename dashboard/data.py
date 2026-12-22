"""
dashboard/data.py
=================
Single data-loading layer for the Zippto Night Owl dashboard.
All pages import from here; data is cached so the pipeline runs once.
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st
from src.config import PROCESSED_DIR, RAW_FILES
from src.data_loader import load_stores, load_customers, load_experiment, load_cost_sheet
from src.unit_economics import (
    run_unit_economics, build_store_night_grid, attach_refunds,
    attach_night_store_cost, calculate_unit_economics, load_cost_params,
)
from src.experiment_analysis import build_user_table, incremental_economics


@st.cache_data(show_spinner="Loading data…")
def load_base() -> dict:
    orders  = pd.read_parquet(PROCESSED_DIR / "cleaned_orders.parquet")
    refunds = pd.read_parquet(PROCESSED_DIR / "cleaned_refunds.parquet")
    stores  = load_stores()
    customers = load_customers()
    experiment = load_experiment()
    return dict(orders=orders, refunds=refunds, stores=stores,
                customers=customers, experiment=experiment)


@st.cache_data(show_spinner="Computing unit economics…")
def load_enriched() -> dict:
    base = load_base()
    result = run_unit_economics(base["orders"], base["refunds"], base["stores"])
    oe = result["orders"]   # orders enriched with all UE columns

    # Attach experiment group to orders
    exp = base["experiment"][["customer_id", "experiment_group"]]
    oe = oe.merge(exp, on="customer_id", how="left")

    # Build user-level experiment table
    user_df = build_user_table(oe, base["experiment"], base["customers"])

    # Incremental economics
    inc = incremental_economics(user_df, oe, base["experiment"])

    result["oe"]          = oe
    result["user_df"]     = user_df
    result["customers"]   = base["customers"]
    result["stores"]      = base["stores"]
    result["experiment"]  = base["experiment"]
    result["refunds"]     = base["refunds"]
    result["incremental"] = inc
    return result


# ── Filter helpers ────────────────────────────────────────────────────────────

def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply sidebar filters to any order-level DataFrame."""
    if filters.get("cities"):
        df = df[df["city"].isin(filters["cities"])]
    if filters.get("period") and filters["period"] != "All":
        is_night = filters["period"] == "Night"
        df = df[df["is_night"] == is_night]
    if filters.get("hour_bands"):
        df = df[df["hour_band"].astype(str).isin(filters["hour_bands"])]
    if filters.get("stores"):
        df = df[df["store_id"].isin(filters["stores"])]
    if filters.get("exp_group") and filters["exp_group"] != "All":
        df = df[df["experiment_group"] == filters["exp_group"]]
    if filters.get("date_range"):
        lo, hi = filters["date_range"]
        df = df[
            (df["created_at_ist"].dt.date >= lo) &
            (df["created_at_ist"].dt.date <= hi)
        ]
    return df


def apply_user_filters(user_df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    if filters.get("cities"):
        user_df = user_df[user_df["city"].isin(filters["cities"])]
    if filters.get("exp_group") and filters["exp_group"] != "All":
        user_df = user_df[user_df["experiment_group"] == filters["exp_group"]]
    return user_df
