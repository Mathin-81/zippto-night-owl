"""
data_cleaning.py
Reproducible cleaning pipeline for Zippto Night Owl orders.

Cleaning steps (in order):
  1.  Normalise city spellings
  2.  Parse & standardise timestamps → created_at_ist (IST, tz-naive)
  3.  Remove exact full-row duplicates
  4.  Remove cross-system duplicates (keep 'app' row)
  5.  Separate REFUNDED rows → cleaned_refunds
  6.  Separate CANCELLED rows → archived
  7.  Remove test orders (is_test=True)
  8.  Cap discount at GMV
  9.  Fill null promo_code with ''
  10. Derive is_night, is_since_launch flags

Raw files are NEVER modified. All outputs go to data/processed/.
"""
import pandas as pd
import numpy as np
from src.config import PROCESSED_DIR, NIGHT_LAUNCH_DATE, NIGHT_HOUR_START, NIGHT_HOUR_END, logger
from src.data_quality import CITY_MAP, _canonical_city

IST_OFFSET = pd.Timedelta("5h30min")
LAUNCH_DT  = pd.Timestamp(NIGHT_LAUNCH_DATE)   # 2026-09-28 00:00:00


# ── Timestamp helpers ─────────────────────────────────────────────────────────

def _to_ist(ts: str) -> pd.Timestamp:
    """Convert a single raw timestamp string to IST (tz-naive)."""
    ts = str(ts).strip()
    if ts.endswith("Z"):
        return pd.to_datetime(ts, utc=True).tz_convert("Asia/Kolkata").tz_localize(None)
    return pd.to_datetime(ts)


def _parse_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add created_at_ist column. Preserve original created_at.
    UTC rows (legacy_pos, ends 'Z') are shifted +5:30.
    IST rows (app, no 'Z') are parsed as-is.
    """
    utc_mask = df["created_at"].str.endswith("Z", na=False)
    ist_naive = pd.to_datetime(df.loc[~utc_mask, "created_at"])
    utc_as_ist = (
        pd.to_datetime(df.loc[utc_mask, "created_at"], utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
    )
    df["created_at_ist"] = pd.concat([ist_naive, utc_as_ist]).sort_index()
    return df


# ── Main pipeline ─────────────────────────────────────────────────────────────

def clean_orders(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """
    Parameters
    ----------
    raw : raw orders DataFrame from data_loader.load_orders()

    Returns
    -------
    cleaned   : delivered orders only, fully cleaned
    refunds   : refund rows with parent_order_id linked
    audit     : dict of before/after counts per step
    """
    audit = {}
    df = raw.copy()
    audit["raw_rows"] = len(df)

    # ── Step 1: Normalise city spellings ──────────────────────────────────────
    df["city"] = df["city"].apply(_canonical_city)
    audit["city_spellings_fixed"] = int(
        (raw["city"] != df["city"]).sum()
    )

    # ── Step 2: Parse timestamps → created_at_ist ─────────────────────────────
    df = _parse_timestamps(df)
    audit["utc_rows_converted"] = int(df["created_at"].str.endswith("Z", na=False).sum())

    # ── Step 3: Remove exact full-row duplicates ──────────────────────────────
    # Compare on original columns only (before we added created_at_ist)
    original_cols = raw.columns.tolist()
    before = len(df)
    df = df.drop_duplicates(subset=original_cols, keep="first")
    audit["exact_duplicates_removed"] = before - len(df)

    # ── Step 4: Remove cross-system duplicates ────────────────────────────────
    # All remaining order_id duplicates are the same order recorded by both
    # app (IST) and legacy_pos (UTC). Keep 'app' row; it has the correct IST ts.
    before = len(df)
    df = df.sort_values(
        "source_system",
        key=lambda s: s.map({"app": 0, "legacy_pos": 1}),
    ).drop_duplicates(subset=["order_id"], keep="first")
    audit["cross_system_duplicates_removed"] = before - len(df)

    # ── Step 5: Separate REFUNDED rows ───────────────────────────────────────
    refunds = df[df["status"] == "REFUNDED"].copy()
    refunds["parent_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    df = df[df["status"] != "REFUNDED"].copy()
    audit["refund_rows_separated"] = len(refunds)

    # ── Step 6: Separate CANCELLED rows ──────────────────────────────────────
    cancelled = df[df["status"] == "CANCELLED"].copy()
    df = df[df["status"] != "CANCELLED"].copy()
    audit["cancelled_rows_separated"] = len(cancelled)

    # ── Step 7: Remove test orders ────────────────────────────────────────────
    before = len(df)
    df = df[~df["is_test"]].copy()
    audit["test_orders_removed"] = before - len(df)

    # ── Step 8: Cap discount at GMV ───────────────────────────────────────────
    capped = (df["discount"] > df["gmv"]).sum()
    df["discount"] = np.minimum(df["discount"], df["gmv"])
    audit["discount_capped_rows"] = int(capped)

    # ── Step 9: Fill null promo_code ──────────────────────────────────────────
    df["promo_code"] = df["promo_code"].fillna("")

    # ── Step 10: Derive business flags ───────────────────────────────────────
    df["is_night"] = (
        (df["created_at_ist"].dt.hour >= NIGHT_HOUR_START) &
        (df["created_at_ist"].dt.hour < NIGHT_HOUR_END)
    )
    df["is_since_launch"] = df["created_at_ist"] >= LAUNCH_DT

    audit["final_delivered_rows"] = len(df)
    audit["final_refund_rows"]    = len(refunds)
    audit["final_cancelled_rows"] = len(cancelled)

    logger.info(
        "Cleaning complete: %d raw -> %d delivered | %d refunds | %d cancelled | %d test removed",
        audit["raw_rows"],
        audit["final_delivered_rows"],
        audit["final_refund_rows"],
        audit["final_cancelled_rows"],
        audit["test_orders_removed"],
    )
    return df, refunds, audit


def save_outputs(cleaned: pd.DataFrame, refunds: pd.DataFrame) -> None:
    """Write cleaned outputs to data/processed/. Never touches data/raw/."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    cleaned_path = PROCESSED_DIR / "cleaned_orders.parquet"
    refunds_path = PROCESSED_DIR / "cleaned_refunds.parquet"

    cleaned.to_parquet(cleaned_path, index=False)
    refunds.to_parquet(refunds_path, index=False)

    logger.info("Saved cleaned_orders.parquet (%d rows)", len(cleaned))
    logger.info("Saved cleaned_refunds.parquet (%d rows)", len(refunds))
