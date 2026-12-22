"""
data_loader.py
Reads raw source files into DataFrames. Never modifies raw data.
"""
import json
import pandas as pd
from src.config import RAW_FILES, logger


def load_orders() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["orders"], dtype={"promo_code": "str"})
    logger.info("Loaded orders: %d rows", len(df))
    return df


def load_customers() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["customers"], parse_dates=["signup_date"])
    logger.info("Loaded customers: %d rows", len(df))
    return df


def load_stores() -> pd.DataFrame:
    return pd.read_csv(RAW_FILES["stores"])


def load_riders() -> pd.DataFrame:
    return pd.read_csv(RAW_FILES["riders"])


def load_experiment() -> pd.DataFrame:
    return pd.read_csv(RAW_FILES["experiment"], parse_dates=["assigned_at"])


def load_cost_rider() -> pd.DataFrame:
    return pd.read_csv(RAW_FILES["cost_rider"])


def load_cost_sheet() -> dict:
    with open(RAW_FILES["cost_sheet"], encoding="utf-8") as f:
        return json.load(f)


def load_all() -> dict:
    return {
        "orders":     load_orders(),
        "customers":  load_customers(),
        "stores":     load_stores(),
        "riders":     load_riders(),
        "experiment": load_experiment(),
        "cost_rider": load_cost_rider(),
        "cost_sheet": load_cost_sheet(),
    }
