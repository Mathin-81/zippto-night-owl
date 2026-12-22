"""
Central configuration for Zippto Night Owl analysis.
All paths are relative to the project root so the project is portable.
"""
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[1]

RAW_DIR       = ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
PROCESSED_DIR = ROOT / "data" / "processed"
QUALITY_DIR   = ROOT / "data" / "quality"
SQL_DIR       = ROOT / "sql"
OUTPUTS_DIR   = ROOT / "outputs"
REPORTS_DIR   = ROOT / "reports"

# Raw source files (read-only – never overwrite)
RAW_FILES = {
    "orders":      RAW_DIR / "orders.csv",
    "customers":   RAW_DIR / "customers.csv",
    "stores":      RAW_DIR / "stores.csv",
    "riders":      RAW_DIR / "riders.csv",
    "experiment":  RAW_DIR / "experiment_assignment.csv",
    "cost_rider":  RAW_DIR / "cost_rider_by_hour.csv",
    "cost_sheet":  RAW_DIR / "cost_sheet.json",
}

# Processed outputs
CLEAN_ORDERS = PROCESSED_DIR / "orders_clean.parquet"
CLEAN_DB     = PROCESSED_DIR / "zippto.duckdb"

# ── Business constants ────────────────────────────────────────────────────────
NIGHT_LAUNCH_DATE = "2026-09-28"   # inclusive, IST
NIGHT_HOUR_START  = 0              # 00:00 IST
NIGHT_HOUR_END    = 4              # exclusive: hours 0,1,2,3

# ── Reproducibility ──────────────────────────────────────────────────────────
RANDOM_SEED = 42

# ── Logging ──────────────────────────────────────────────────────────────────
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("zippto")
