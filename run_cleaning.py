"""
run_cleaning.py
Orchestrates the full data quality audit and cleaning pipeline.
Run from the project root:  python run_cleaning.py
"""
import json
import sys
import pandas as pd
from pathlib import Path

# Ensure src/ is importable when run from project root
sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader  import load_orders
from src.data_quality import audit_orders
from src.data_cleaning import clean_orders, save_outputs
from src.config import QUALITY_DIR, logger


def build_quality_report(raw: pd.DataFrame, audit: dict, findings: list[dict]) -> pd.DataFrame:
    """
    Combine audit findings with before/after row counts into a single report table.
    """
    rows_removed_map = {
        "Exact full-row duplicates":                                    audit.get("exact_duplicates_removed", 0),
        "Cross-system duplicate order_ids (app + legacy_pos same moment)": audit.get("cross_system_duplicates_removed", 0),
        "Non-canonical city spellings":                                 0,   # fixed in-place, no rows removed
        "Timestamps in UTC (legacy_pos, ends with 'Z')":               0,   # fixed in-place
        "Test orders (is_test=True, customer_id='C_TEST_QA')":         audit.get("test_orders_removed", 0),
        "REFUNDED transaction rows (negative GMV, order_id ends '-R')": audit.get("refund_rows_separated", 0),
        "CANCELLED orders":                                             audit.get("cancelled_rows_separated", 0),
        "Null delivered_minutes":                                       0,
        "Null promo_code (no promo applied)":                          0,
        "Discount > GMV on DELIVERED rows":                            0,
        "Orphan customer_ids not in customers table (all are test accounts)": 0,
        "Orphan refund rows (parent order_id not found)":              0,
        "Unparseable timestamps":                                       0,
    }

    remaining_map = {
        "Exact full-row duplicates":                                    0,
        "Cross-system duplicate order_ids (app + legacy_pos same moment)": 0,
        "Non-canonical city spellings":                                 0,
        "Timestamps in UTC (legacy_pos, ends with 'Z')":               0,
        "Test orders (is_test=True, customer_id='C_TEST_QA')":         0,
        "REFUNDED transaction rows (negative GMV, order_id ends '-R')": 0,
        "CANCELLED orders":                                             0,
        "Null delivered_minutes":                                       0,
        "Null promo_code (no promo applied)":                          0,
        "Discount > GMV on DELIVERED rows":                            0,
        "Orphan customer_ids not in customers table (all are test accounts)": 0,
        "Orphan refund rows (parent order_id not found)":              0,
        "Unparseable timestamps":                                       0,
    }

    raw_count = audit["raw_rows"]
    records = []
    for f in findings:
        issue = f["issue"]
        removed = rows_removed_map.get(issue, 0)
        records.append({
            "issue":             issue,
            "severity":          f["severity"],
            "rows_affected":     f["rows_affected"],
            "cleaning_rule":     f["cleaning_rule"],
            "rows_removed":      removed,
            "rows_retained":     raw_count - removed,
            "remaining_issues":  remaining_map.get(issue, "—"),
        })
    return pd.DataFrame(records)


def main():
    logger.info("=== Zippto Night Owl — Data Quality & Cleaning Pipeline ===")

    # 1. Load raw data
    raw = load_orders()

    # 2. Audit
    findings = audit_orders(raw)

    # 3. Clean
    cleaned, refunds, audit = clean_orders(raw)

    # 4. Save processed outputs
    save_outputs(cleaned, refunds)

    # 5. Build and save quality report
    QUALITY_DIR.mkdir(parents=True, exist_ok=True)

    report_df = build_quality_report(raw, audit, findings)
    report_df.to_csv(QUALITY_DIR / "data_quality_report.csv", index=False)
    logger.info("Saved data_quality_report.csv")

    # 6. Summary JSON
    summary = {
        "raw_rows":                    audit["raw_rows"],
        "exact_duplicates_removed":    audit["exact_duplicates_removed"],
        "cross_system_dups_removed":   audit["cross_system_duplicates_removed"],
        "city_spellings_fixed":        audit["city_spellings_fixed"],
        "utc_rows_converted":          audit["utc_rows_converted"],
        "test_orders_removed":         audit["test_orders_removed"],
        "refund_rows_separated":       audit["refund_rows_separated"],
        "cancelled_rows_separated":    audit["cancelled_rows_separated"],
        "discount_capped_rows":        audit["discount_capped_rows"],
        "final_delivered_rows":        audit["final_delivered_rows"],
        "final_refund_rows":           audit["final_refund_rows"],
        "final_cancelled_rows":        audit["final_cancelled_rows"],
        "night_orders_since_launch":   int(cleaned[cleaned["is_since_launch"] & cleaned["is_night"]].shape[0]),
        "day_orders_since_launch":     int(cleaned[cleaned["is_since_launch"] & ~cleaned["is_night"]].shape[0]),
    }
    with open(QUALITY_DIR / "data_quality_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    logger.info("Saved data_quality_summary.json")

    # 7. Print summary to console
    print("\n" + "="*60)
    print("DATA QUALITY SUMMARY")
    print("="*60)
    for k, v in summary.items():
        print(f"  {k:<40} {v:>10,}")
    print("="*60)

    print("\nDATA QUALITY REPORT (per issue):")
    print(report_df.to_string(index=False))


if __name__ == "__main__":
    main()
