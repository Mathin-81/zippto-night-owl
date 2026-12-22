-- Q11: Number of raw rows with timestamps in UTC
-- UTC rows are identified by the 'Z' suffix on created_at (legacy_pos source system)
-- This query runs against the raw orders table (before cleaning)
-- Denominator: all 340,249 raw rows

SELECT
    COUNT(*)                                                          AS total_raw_rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END)            AS utc_rows,
    SUM(CASE WHEN created_at NOT LIKE '%Z' THEN 1 ELSE 0 END)        AS ist_rows,
    ROUND(
        SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*),
    2)                                                                AS utc_pct
FROM   raw_orders;

-- Cross-check: UTC rows should match legacy_pos source_system rows
SELECT
    source_system,
    COUNT(*)                                                          AS rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END)            AS utc_rows
FROM   raw_orders
GROUP  BY source_system;
