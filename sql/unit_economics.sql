-- =============================================================================
-- unit_economics.sql
-- Contribution margin calculations for Zippto Night Owl
-- Run against: data/processed/zippto.duckdb  (built by run_unit_economics.py)
-- All formulas match src/unit_economics.py exactly.
-- =============================================================================

-- ── Cost parameters (inline — sourced from cost_sheet.json) ──────────────────
-- gross_margin_on_goods          : 0.22
-- packaging_cost_per_order       : 7.00
-- night_store_cost_per_store_night: 2300.00
-- Net revenue = 0.22 * (gmv - discount - refund_abs) + delivery_fee

-- ── 1. Store × night grid (all nights since launch, including zero-order) ─────
CREATE OR REPLACE TABLE store_night_grid AS
WITH
  night_enabled_stores AS (
    SELECT store_id, city
    FROM   stores
    WHERE  night_enabled = TRUE
  ),
  calendar_nights AS (
    SELECT CAST(generate_series AS DATE) AS night_date
    FROM   generate_series(DATE '2026-09-28', (SELECT MAX(created_at_ist::DATE) FROM orders_clean), INTERVAL '1 day')
  ),
  full_grid AS (
    SELECT s.store_id, s.city, c.night_date
    FROM   night_enabled_stores s
    CROSS  JOIN calendar_nights c
  ),
  actual_night_orders AS (
    SELECT
      store_id,
      created_at_ist::DATE AS night_date,
      COUNT(*) AS night_orders
    FROM   orders_clean
    WHERE  is_night = TRUE
      AND  is_since_launch = TRUE
    GROUP  BY store_id, created_at_ist::DATE
  )
SELECT
  g.store_id,
  g.city,
  g.night_date,
  COALESCE(a.night_orders, 0)                                          AS night_orders,
  2300.0                                                               AS total_store_cost,
  CASE
    WHEN COALESCE(a.night_orders, 0) > 0
    THEN 2300.0 / COALESCE(a.night_orders, 0)
    ELSE NULL   -- zero-order night: cost exists but unallocatable per-order
  END                                                                  AS cost_per_order
FROM full_grid g
LEFT JOIN actual_night_orders a
  ON  g.store_id  = a.store_id
  AND g.night_date = a.night_date
;

-- ── 2. Refund amounts aggregated to parent order ──────────────────────────────
CREATE OR REPLACE TABLE order_refunds AS
SELECT
  parent_order_id,
  SUM(ABS(gmv)) AS refund_abs
FROM   refunds_clean
GROUP  BY parent_order_id
;

-- ── 3. Per-order unit economics ───────────────────────────────────────────────
CREATE OR REPLACE TABLE order_economics AS
WITH
  orders_with_refunds AS (
    SELECT
      o.*,
      COALESCE(r.refund_abs, 0.0)                                      AS refund_abs
    FROM   orders_clean o
    LEFT   JOIN order_refunds r ON o.order_id = r.parent_order_id
  ),
  orders_with_store_cost AS (
    SELECT
      o.*,
      CASE
        WHEN o.is_night = TRUE AND o.is_since_launch = TRUE
        THEN COALESCE(g.cost_per_order, 0.0)
        ELSE 0.0
      END                                                              AS night_store_cost_per_order
    FROM   orders_with_refunds o
    LEFT   JOIN store_night_grid g
      ON   o.store_id          = g.store_id
      AND  o.created_at_ist::DATE = g.night_date
  )
SELECT
  order_id,
  customer_id,
  store_id,
  rider_id,
  city,
  created_at_ist,
  EXTRACT(HOUR FROM created_at_ist)                                    AS hour,
  is_night,
  is_since_launch,
  CASE WHEN is_night THEN 'Night' ELSE 'Day' END                       AS period,
  CASE
    WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0  AND 3  THEN 'Night (00-03)'
    WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 4  AND 5  THEN 'Shoulder (04-05)'
    WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 6  AND 11 THEN 'Morning (06-11)'
    WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
    WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 18 AND 21 THEN 'Evening (18-21)'
    ELSE                                                               'Late (22-23)'
  END                                                                  AS hour_band,
  gmv,
  discount,
  delivery_fee,
  refund_abs,
  -- Net GMV
  gmv - discount - refund_abs                                          AS net_gmv,
  -- Net revenue (cost_sheet formula)
  0.22 * (gmv - discount - refund_abs) + delivery_fee                 AS net_revenue,
  -- Rider cost (joined from cost_rider_by_hour)
  rc.rider_cost_per_order                                              AS rider_cost,
  -- Packaging
  7.0                                                                  AS packaging_cost,
  -- Night store cost (allocated)
  night_store_cost_per_order,
  -- Contribution margin
  (0.22 * (gmv - discount - refund_abs) + delivery_fee)
    - rc.rider_cost_per_order
    - 7.0
    - night_store_cost_per_order                                       AS contribution_margin
FROM   orders_with_store_cost o
JOIN   cost_rider_by_hour rc
  ON   CAST(EXTRACT(HOUR FROM o.created_at_ist) AS INTEGER) = rc.hour
;

-- ── 4. Summary by period (Night vs Day) ──────────────────────────────────────
CREATE OR REPLACE TABLE summary_by_period AS
SELECT
  period,
  COUNT(*)                                    AS orders,
  ROUND(SUM(gmv),          0)                AS total_gmv,
  ROUND(SUM(discount),     0)                AS total_discount,
  ROUND(SUM(refund_abs),   0)                AS total_refund,
  ROUND(SUM(net_gmv),      0)                AS total_net_gmv,
  ROUND(SUM(net_revenue),  0)                AS total_net_revenue,
  ROUND(SUM(rider_cost),   0)                AS total_rider_cost,
  ROUND(SUM(packaging_cost),0)               AS total_packaging,
  ROUND(SUM(night_store_cost_per_order), 0)  AS total_night_store_cost,
  ROUND(SUM(contribution_margin), 0)         AS total_cm,
  ROUND(AVG(gmv),          2)                AS avg_gmv,
  ROUND(AVG(net_revenue),  2)                AS avg_net_revenue,
  ROUND(AVG(contribution_margin), 2)         AS avg_cm,
  ROUND(SUM(contribution_margin) / NULLIF(SUM(net_revenue),0) * 100, 2) AS cm_margin_pct
FROM   order_economics
WHERE  is_since_launch = TRUE
GROUP  BY period
ORDER  BY period DESC
;

-- ── 5. Summary by city and period ────────────────────────────────────────────
CREATE OR REPLACE TABLE summary_by_city AS
SELECT
  city,
  period,
  COUNT(*)                                    AS orders,
  ROUND(SUM(gmv),          0)                AS total_gmv,
  ROUND(SUM(net_revenue),  0)                AS total_net_revenue,
  ROUND(SUM(rider_cost),   0)                AS total_rider_cost,
  ROUND(SUM(night_store_cost_per_order), 0)  AS total_night_store_cost,
  ROUND(SUM(contribution_margin), 0)         AS total_cm,
  ROUND(AVG(contribution_margin), 2)         AS avg_cm,
  ROUND(SUM(contribution_margin) / NULLIF(SUM(net_revenue),0) * 100, 2) AS cm_margin_pct
FROM   order_economics
WHERE  is_since_launch = TRUE
GROUP  BY city, period
ORDER  BY city, period DESC
;

-- ── 6. Summary by hour band ───────────────────────────────────────────────────
CREATE OR REPLACE TABLE summary_by_hour AS
SELECT
  hour_band,
  COUNT(*)                                    AS orders,
  ROUND(AVG(gmv),          2)                AS avg_gmv,
  ROUND(AVG(net_revenue),  2)                AS avg_net_revenue,
  ROUND(AVG(rider_cost),   2)                AS avg_rider_cost,
  ROUND(AVG(night_store_cost_per_order), 2)  AS avg_night_store_cost,
  ROUND(AVG(contribution_margin), 2)         AS avg_cm,
  ROUND(SUM(contribution_margin), 0)         AS total_cm,
  ROUND(SUM(contribution_margin) / NULLIF(SUM(net_revenue),0) * 100, 2) AS cm_margin_pct
FROM   order_economics
WHERE  is_since_launch = TRUE
GROUP  BY hour_band
ORDER  BY MIN(hour)
;

-- ── 7. Waterfall (since launch, all orders) ───────────────────────────────────
CREATE OR REPLACE TABLE waterfall AS
SELECT 'GMV'                    AS step, ROUND(SUM(gmv),0)                              AS value FROM order_economics WHERE is_since_launch UNION ALL
SELECT '- Discounts',                    ROUND(-SUM(discount),0)                        FROM order_economics WHERE is_since_launch UNION ALL
SELECT '- Refunds',                      ROUND(-SUM(refund_abs),0)                      FROM order_economics WHERE is_since_launch UNION ALL
SELECT '= Net GMV',                      ROUND(SUM(net_gmv),0)                          FROM order_economics WHERE is_since_launch UNION ALL
SELECT 'Net Revenue',                    ROUND(SUM(net_revenue),0)                      FROM order_economics WHERE is_since_launch UNION ALL
SELECT '- Rider Cost',                   ROUND(-SUM(rider_cost),0)                      FROM order_economics WHERE is_since_launch UNION ALL
SELECT '- Packaging',                    ROUND(-SUM(packaging_cost),0)                  FROM order_economics WHERE is_since_launch UNION ALL
SELECT '- Night Store Cost',             ROUND(-SUM(night_store_cost_per_order),0)      FROM order_economics WHERE is_since_launch UNION ALL
SELECT '= Contribution Margin',          ROUND(SUM(contribution_margin),0)              FROM order_economics WHERE is_since_launch
;

-- ── 8. Reconciliation checks ──────────────────────────────────────────────────
-- These should all return 0 rows if calculations are correct.

-- Check 1: night store cost total matches grid total
SELECT 'night_store_cost_reconciliation' AS check_name,
  ABS(
    (SELECT SUM(night_store_cost_per_order) FROM order_economics WHERE is_since_launch AND is_night)
    - (SELECT SUM(total_store_cost) FROM store_night_grid)
  ) AS discrepancy_inr
;

-- Check 2: no negative net_gmv on non-refunded orders
SELECT 'negative_net_gmv' AS check_name, COUNT(*) AS failing_rows
FROM   order_economics
WHERE  net_gmv < -0.01 AND refund_abs = 0
;

-- Check 3: rider cost matches cost_rider_by_hour for every hour
SELECT 'rider_cost_mismatch' AS check_name, COUNT(*) AS failing_rows
FROM   order_economics o
JOIN   cost_rider_by_hour rc ON CAST(o.hour AS INTEGER) = rc.hour
WHERE  ABS(o.rider_cost - rc.rider_cost_per_order) > 0.001
;
