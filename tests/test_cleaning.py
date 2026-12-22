"""
tests/test_cleaning.py
Automated validation checks on the cleaned parquet outputs.
Run from project root:  python -m pytest tests/ -v
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))

import pytest
import pandas as pd
from src.config import PROCESSED_DIR

CLEANED  = PROCESSED_DIR / "cleaned_orders.parquet"
REFUNDS  = PROCESSED_DIR / "cleaned_refunds.parquet"


@pytest.fixture(scope="module")
def cleaned():
    return pd.read_parquet(CLEANED)


@pytest.fixture(scope="module")
def refunds():
    return pd.read_parquet(REFUNDS)


# ── Status ────────────────────────────────────────────────────────────────────

def test_only_delivered(cleaned):
    assert (cleaned["status"] == "DELIVERED").all(), "Non-DELIVERED rows found in cleaned_orders"


def test_no_refunds_in_cleaned(cleaned):
    assert "REFUNDED" not in cleaned["status"].values


def test_no_cancelled_in_cleaned(cleaned):
    assert "CANCELLED" not in cleaned["status"].values


# ── Test orders ───────────────────────────────────────────────────────────────

def test_no_test_orders(cleaned):
    assert cleaned["is_test"].sum() == 0, "Test orders still present"


# ── Duplicates ────────────────────────────────────────────────────────────────

def test_no_duplicate_order_ids(cleaned):
    assert cleaned["order_id"].duplicated().sum() == 0, "Duplicate order_ids remain"


# ── City spellings ────────────────────────────────────────────────────────────

def test_canonical_cities(cleaned):
    valid = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
    assert set(cleaned["city"].unique()).issubset(valid), f"Unexpected cities: {set(cleaned['city'].unique()) - valid}"


# ── Timestamps ────────────────────────────────────────────────────────────────

def test_created_at_ist_exists(cleaned):
    assert "created_at_ist" in cleaned.columns


def test_no_null_timestamps(cleaned):
    assert cleaned["created_at_ist"].isnull().sum() == 0


def test_timestamp_range(cleaned):
    assert cleaned["created_at_ist"].min() >= pd.Timestamp("2026-08-03")
    assert cleaned["created_at_ist"].max() <= pd.Timestamp("2026-11-30")


# ── GMV / financials ──────────────────────────────────────────────────────────

def test_no_negative_gmv(cleaned):
    assert (cleaned["gmv"] >= 0).all(), "Negative GMV in cleaned orders"


def test_discount_le_gmv(cleaned):
    assert (cleaned["discount"] <= cleaned["gmv"]).all(), "Discount exceeds GMV"


def test_no_null_gmv(cleaned):
    assert cleaned["gmv"].isnull().sum() == 0


# ── Delivered minutes ─────────────────────────────────────────────────────────

def test_no_null_delivered_minutes(cleaned):
    assert cleaned["delivered_minutes"].isnull().sum() == 0, "Null delivered_minutes in DELIVERED rows"


# ── Business flags ────────────────────────────────────────────────────────────

def test_is_night_flag(cleaned):
    night = cleaned[cleaned["is_night"]]
    assert (night["created_at_ist"].dt.hour < 4).all()
    day = cleaned[~cleaned["is_night"]]
    assert (day["created_at_ist"].dt.hour >= 4).all()


def test_is_since_launch_flag(cleaned):
    launch = pd.Timestamp("2026-09-28")
    since = cleaned[cleaned["is_since_launch"]]
    assert (since["created_at_ist"] >= launch).all()
    before = cleaned[~cleaned["is_since_launch"]]
    assert (before["created_at_ist"] < launch).all()


# ── Refunds ───────────────────────────────────────────────────────────────────

def test_refunds_all_negative_gmv(refunds):
    assert (refunds["gmv"] < 0).all(), "Non-negative GMV in refunds"


def test_refunds_have_parent_order_id(refunds):
    assert "parent_order_id" in refunds.columns


def test_refund_status(refunds):
    assert (refunds["status"] == "REFUNDED").all()


# ── Row count sanity ──────────────────────────────────────────────────────────

def test_cleaned_row_count(cleaned):
    # Must be between 300k and 325k after all exclusions
    assert 300_000 <= len(cleaned) <= 325_000, f"Unexpected row count: {len(cleaned)}"


def test_refund_row_count(refunds):
    assert 9_000 <= len(refunds) <= 11_000, f"Unexpected refund count: {len(refunds)}"
