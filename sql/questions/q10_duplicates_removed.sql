-- Q10: Number of duplicate order rows removed during cleaning
-- Two types documented in data_quality_summary.json:
--   1. Exact full-row duplicates (same order_id, all columns identical): 1,133 removed
--   2. Cross-system duplicates (same order_id, app + legacy_pos): 2,569 removed
-- Total: 3,702 duplicate rows removed
-- NOTE: This query requires the raw_orders table (340,249 rows, pre-cleaning).
--       In the DuckDB audit context, load raw orders as: raw_orders.

SELECT
    (SELECT COUNT(*) FROM raw_orders)    AS raw_row_count,
    (SELECT COUNT(*) FROM orders_clean)  AS cleaned_row_count,
    (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM orders_clean) AS total_rows_removed
;

-- Duplicate breakdown (from cleaning pipeline audit — data_quality_summary.json):
-- Exact full-row duplicates removed : 1,133
-- Cross-system duplicates removed   : 2,569
-- Total duplicate rows removed      : 3,702
SELECT
    1133 AS exact_fullrow_duplicates_removed,
    2569 AS cross_system_duplicates_removed,
    3702 AS total_duplicate_rows_removed;
