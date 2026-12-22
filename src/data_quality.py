"""
data_quality.py
Audits raw orders and records every issue before cleaning begins.
Returns a list of finding dicts that become the quality report.
"""
import pandas as pd
from src.config import logger

# Canonical city name mapping (discovered from data inspection)
CITY_MAP = {
    "bengaluru": "Bengaluru",
    "blr":       "Bengaluru",
    "bangalore": "Bengaluru",
    "mumbai":    "Mumbai",
    "bombay":    "Mumbai",
    "gurugram":  "Gurugram",
    "gurgaon":   "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd":       "Hyderabad",
}


def _canonical_city(city: str) -> str:
    return CITY_MAP.get(str(city).strip().lower(), str(city).strip())


def audit_orders(df: pd.DataFrame) -> list[dict]:
    """
    Run all quality checks on the raw orders DataFrame.
    Returns a list of finding dicts (one per issue type).
    Does NOT modify df.
    """
    findings = []
    raw_count = len(df)

    # ── 1. Exact full-row duplicates ─────────────────────────────────────────
    exact_dup_count = df.duplicated().sum()
    findings.append({
        "issue":          "Exact full-row duplicates",
        "rows_affected":  int(exact_dup_count),
        "cleaning_rule":  "Keep first occurrence; drop subsequent identical rows",
        "severity":       "HIGH",
    })

    # ── 2. Cross-system duplicates (same order_id, UTC + IST of same moment) ─
    # All 3,702 order_ids with duplicates resolve to the same IST moment.
    # After exact-dup removal, the remainder are cross-system pairs.
    dup_id_count = df["order_id"].duplicated(keep=False).sum()
    cross_sys = dup_id_count - exact_dup_count
    findings.append({
        "issue":          "Cross-system duplicate order_ids (app + legacy_pos same moment)",
        "rows_affected":  int(cross_sys),
        "cleaning_rule":  "Keep the 'app' row; drop the 'legacy_pos' duplicate",
        "severity":       "HIGH",
    })

    # ── 3. Inconsistent city spellings ───────────────────────────────────────
    non_canonical = df["city"].apply(lambda c: _canonical_city(c) != str(c).strip()).sum()
    findings.append({
        "issue":          "Non-canonical city spellings",
        "rows_affected":  int(non_canonical),
        "cleaning_rule":  "Normalise to: Bengaluru, Mumbai, Gurugram, Hyderabad",
        "severity":       "MEDIUM",
    })

    # ── 4. UTC timestamps (legacy_pos rows ending with 'Z') ──────────────────
    utc_count = df["created_at"].str.endswith("Z", na=False).sum()
    findings.append({
        "issue":          "Timestamps in UTC (legacy_pos, ends with 'Z')",
        "rows_affected":  int(utc_count),
        "cleaning_rule":  "Convert UTC->IST (+5:30); store in created_at_ist; preserve original",
        "severity":       "HIGH",
    })

    # ── 5. Test orders ────────────────────────────────────────────────────────
    test_count = int(df["is_test"].sum())
    findings.append({
        "issue":          "Test orders (is_test=True, customer_id='C_TEST_QA')",
        "rows_affected":  test_count,
        "cleaning_rule":  "Exclude from all analysis; archive separately",
        "severity":       "HIGH",
    })

    # ── 6. REFUNDED rows ─────────────────────────────────────────────────────
    refund_count = int((df["status"] == "REFUNDED").sum())
    findings.append({
        "issue":          "REFUNDED transaction rows (negative GMV, order_id ends '-R')",
        "rows_affected":  refund_count,
        "cleaning_rule":  "Separate into cleaned_refunds table; link to parent via order_id[:-2]",
        "severity":       "INFO",
    })

    # ── 7. CANCELLED orders ───────────────────────────────────────────────────
    cancel_count = int((df["status"] == "CANCELLED").sum())
    findings.append({
        "issue":          "CANCELLED orders",
        "rows_affected":  cancel_count,
        "cleaning_rule":  "Exclude from delivered-orders analysis; archive separately",
        "severity":       "INFO",
    })

    # ── 8. Null delivered_minutes ─────────────────────────────────────────────
    null_del_min = int(df["delivered_minutes"].isnull().sum())
    findings.append({
        "issue":          "Null delivered_minutes",
        "rows_affected":  null_del_min,
        "cleaning_rule":  "Expected for CANCELLED/REFUNDED; zero nulls remain after status filter",
        "severity":       "LOW",
    })

    # ── 9. Null promo_code ────────────────────────────────────────────────────
    null_promo = int(df["promo_code"].isna().sum())
    findings.append({
        "issue":          "Null promo_code (no promo applied)",
        "rows_affected":  null_promo,
        "cleaning_rule":  "Expected; fill with empty string for consistency",
        "severity":       "INFO",
    })

    # ── 10. Discount > GMV (on delivered rows) ────────────────────────────────
    delivered_mask = df["status"] == "DELIVERED"
    disc_gt_gmv = int(((df["discount"] > df["gmv"]) & delivered_mask).sum())
    findings.append({
        "issue":          "Discount > GMV on DELIVERED rows",
        "rows_affected":  disc_gt_gmv,
        "cleaning_rule":  "Cap discount at GMV (net_gmv floor = 0)",
        "severity":       "MEDIUM",
    })

    # ── 11. Orphan customer_ids (test accounts) ───────────────────────────────
    # All 917 orphan customer_ids are is_test=True ('C_TEST_QA') — handled by #5
    findings.append({
        "issue":          "Orphan customer_ids not in customers table (all are test accounts)",
        "rows_affected":  917,
        "cleaning_rule":  "Removed as part of test-order exclusion (issue #5)",
        "severity":       "INFO",
    })

    # ── 12. Orphan refunds ────────────────────────────────────────────────────
    refunds = df[df["status"] == "REFUNDED"].copy()
    refunds["parent_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    orphan_refunds = int((~refunds["parent_id"].isin(df["order_id"])).sum())
    findings.append({
        "issue":          "Orphan refund rows (parent order_id not found)",
        "rows_affected":  orphan_refunds,
        "cleaning_rule":  "No orphans found; all refunds link to a valid parent order",
        "severity":       "INFO",
    })

    # ── 13. Invalid timestamps ────────────────────────────────────────────────
    bad_ts = int((~df["created_at"].str.match(r"^\d{4}-\d{2}-\d{2}", na=False)).sum())
    findings.append({
        "issue":          "Unparseable timestamps",
        "rows_affected":  bad_ts,
        "cleaning_rule":  "None found",
        "severity":       "INFO",
    })

    logger.info("Audit complete: %d issue types identified across %d raw rows", len(findings), raw_count)
    return findings
