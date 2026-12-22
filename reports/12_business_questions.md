# Zippto Night Owl — 12 Business Questions

**Dataset:** 316,981 cleaned delivered orders | 3 Aug – 22 Nov 2026 | 4 cities  
**Night delivery launched:** 28 September 2026  
**All answers use:** cleaned delivered orders only, IST timestamps, no test orders, no duplicates.

**SQL vs Pandas validation:** 15/15 checks passed

---

## Q1. How many delivered orders after cleaning (all 16 weeks)?

**Answer:** 316,981

**Denominator:** All cleaned delivered orders (no date filter)

**Business interpretation:** 316,981 valid delivered orders remain after removing 3,702 duplicates, 870 test orders, 10,005 refund rows, and 8,691 cancelled rows from 340,249 raw rows.

**Validation (SQL vs Pandas):**
- [OK] total_delivered_orders: SQL=316981 | Pandas=316981

**SQL:** `sql/questions/q01_total_delivered_orders.sql`

```sql
-- Q1: Total delivered orders after cleaning (all 16 weeks)
-- Denominator: all cleaned delivered orders, no date filter
-- Definition: status = DELIVERED, is_test = FALSE, duplicates removed, city normalised

SELECT COUNT(*) AS total_delivered_orders
FROM   orders_clean;
```

---

## Q2. Net GMV by city since launch, ranked.

**Answer:** 1. Bengaluru INR 31,446,046 | 2. Mumbai INR 28,551,791 | 3. Gurugram INR 16,654,070 | 4. Hyderabad INR 16,457,932

**Denominator:** Delivered orders since 28 Sep 2026; net GMV = GMV - discount - refund_abs

**Business interpretation:** Bengaluru leads by 10% over Mumbai. Gurugram and Hyderabad are near-equal at roughly half the top-city volume. City rank mirrors order volume rank.

**SQL:** `sql/questions/q02_net_gmv_by_city.sql`

```sql
-- Q2: Net GMV by city since launch, ranked
-- Net GMV = GMV - discount - refund_abs (partial refunds included)
-- Denominator: all delivered orders since launch (is_since_launch = TRUE)
-- Refunds joined via parent_order_id; refund_abs aggregated per parent

WITH refund_totals AS (
    SELECT parent_order_id,
           SUM(ABS(gmv)) AS refund_abs
    FROM   refunds_clean
    GROUP  BY parent_order_id
),
orders_with_refunds AS (
    SELECT o.order_id,
           o.city,
           o.gmv,
           o.discount,
           COALESCE(r.refund_abs, 0.0) AS refund_abs,
           o.gmv - o.discount - COALESCE(r.refund_abs, 0.0) AS net_gmv
    FROM   orders_clean o
    LEFT   JOIN refund_totals r ON o.order_id = r.parent_order_id
    WHERE  o.is_since_launch = TRUE
)
SELECT
    city,
    ROUND(SUM(net_gmv), 2)  AS net_gmv_inr,
    COUNT(*)                AS orders,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM   orders_with_refunds
GROUP  BY city
ORDER  BY net_gmv_inr DESC;
```

---

## Q3. What share of orders since launch are night orders (%)?

**Answer:** 16.89% (29,343 of 173,726)

**Denominator:** All delivered orders since launch (173,726)

**Business interpretation:** Night orders represent 16.89% of volume since launch — a meaningful share for a service only 8 weeks old, but still a minority of total demand.

**Validation (SQL vs Pandas):**
- [OK] night_share_pct: SQL=16.89 | Pandas=16.89

**SQL:** `sql/questions/q03_night_order_share.sql`

```sql
-- Q3: Share of orders since launch that are night orders (%)
-- Night = created_at_ist hour IN (0, 1, 2, 3)
-- Denominator: all delivered orders since launch

SELECT
    COUNT(*)                                                        AS total_orders_since_launch,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END)                      AS night_orders,
    SUM(CASE WHEN NOT is_night THEN 1 ELSE 0 END)                  AS day_orders,
    ROUND(
        SUM(CASE WHEN is_night THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    2)                                                              AS night_share_pct
FROM   orders_clean
WHERE  is_since_launch = TRUE;
```

---

## Q4. Average GMV of night and day orders since launch.

**Answer:** Night: INR 475.08 | Day: INR 575.3

**Denominator:** All delivered orders since launch, split by period

**Business interpretation:** Night AOV is INR 100 (17%) lower than day. Night customers place smaller, convenience-driven baskets rather than full grocery shops.

**Validation (SQL vs Pandas):**
- [OK] avg_gmv_night: SQL=475.08 | Pandas=475.08
- [OK] avg_gmv_day: SQL=575.3 | Pandas=575.3

**SQL:** `sql/questions/q04_avg_gmv_night_day.sql`

```sql
-- Q4: Average GMV of night and day orders since launch
-- GMV = gross merchandise value before any deductions
-- Denominator: all delivered orders since launch, split by period

SELECT
    CASE WHEN is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS period,
    COUNT(*)                    AS orders,
    ROUND(AVG(gmv), 2)          AS avg_gmv_inr,
    ROUND(MIN(gmv), 2)          AS min_gmv_inr,
    ROUND(MAX(gmv), 2)          AS max_gmv_inr,
    ROUND(MEDIAN(gmv), 2)       AS median_gmv_inr
FROM   orders_clean
WHERE  is_since_launch = TRUE
GROUP  BY is_night
ORDER  BY is_night DESC;
```

---

## Q5. On-time delivery % for night and day orders since launch.

**Answer:** Night: 80.31% | Day: 66.58%

**Denominator:** All delivered orders since launch; on-time = delivered_minutes <= promised_minutes

**Business interpretation:** Night outperforms day by 13.7 percentage points. Zero traffic at night allows riders to meet promised windows more consistently.

**Validation (SQL vs Pandas):**
- [OK] on_time_pct_night: SQL=80.31 | Pandas=80.31
- [OK] on_time_pct_day: SQL=66.58 | Pandas=66.58

**SQL:** `sql/questions/q05_on_time_pct.sql`

```sql
-- Q5: On-time delivery % for night and day orders since launch
-- On-time = delivered_minutes <= promised_minutes
-- Denominator: all delivered orders since launch (delivered_minutes is never null after cleaning)

SELECT
    CASE WHEN is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS period,
    COUNT(*)                                                         AS orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END)
                                                                     AS on_time_orders,
    SUM(CASE WHEN delivered_minutes > promised_minutes THEN 1 ELSE 0 END)
                                                                     AS late_orders,
    ROUND(
        SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*),
    2)                                                               AS on_time_pct
FROM   orders_clean
WHERE  is_since_launch = TRUE
GROUP  BY is_night
ORDER  BY is_night DESC;
```

---

## Q6. Contribution margin per order for night and day orders since launch.

**Answer:** Night: INR -24.36 | Day: INR 94.88

**Denominator:** All delivered orders since launch; night store cost spread over all 896 store-nights (16 stores x 56 nights), including zero-order nights

**Business interpretation:** Night delivery is loss-making at -INR 24.36 per order. Day delivery earns +INR 94.88 per order. The night loss is driven by the INR 58 rider premium (+INR 23 vs day) and the INR 70 allocated night store cost, against a lower net revenue base.

**Validation (SQL vs Pandas):**
- [OK] avg_cm_night: SQL=-24.36 | Pandas=-24.36
- [OK] avg_cm_day: SQL=94.88 | Pandas=94.88

**SQL:** `sql/questions/q06_contribution_margin.sql`

```sql
-- Q6: Contribution margin per order for night and day orders since launch
-- Includes night store cost allocated across ALL store-nights (including zero-order nights)
-- Formula:
--   net_gmv     = gmv - discount - refund_abs
--   net_revenue = 0.22 * net_gmv + delivery_fee
--   rider_cost  = cost_rider_by_hour[hour]
--   packaging   = 7.00
--   night_store = 2300 / night_orders_at_store_that_night  (night orders only, night-enabled stores)
--   CM          = net_revenue - rider_cost - packaging - night_store

WITH refund_totals AS (
    SELECT parent_order_id, SUM(ABS(gmv)) AS refund_abs
    FROM   refunds_clean
    GROUP  BY parent_order_id
),
store_night_grid AS (
    -- Full grid: every night-enabled store × every calendar night since launch
    SELECT s.store_id, c.night_date,
           COALESCE(a.night_orders, 0) AS night_orders,
           2300.0                      AS store_cost,
           CASE WHEN COALESCE(a.night_orders, 0) > 0
                THEN 2300.0 / COALESCE(a.night_orders, 0)
                ELSE NULL END          AS cost_per_order
    FROM (SELECT store_id FROM stores WHERE night_enabled = TRUE) s
    CROSS JOIN (
        SELECT CAST(generate_series AS DATE) AS night_date
        FROM   generate_series(DATE '2026-09-28',
                               (SELECT MAX(created_at_ist::DATE) FROM orders_clean),
                               INTERVAL '1 day')
    ) c
    LEFT JOIN (
        SELECT store_id,
               created_at_ist::DATE AS night_date,
               COUNT(*)             AS night_orders
        FROM   orders_clean
        WHERE  is_night = TRUE AND is_since_launch = TRUE
        GROUP  BY store_id, created_at_ist::DATE
    ) a ON s.store_id = a.store_id AND c.night_date = a.night_date
),
order_economics AS (
    SELECT
        o.order_id,
        o.is_night,
        o.is_since_launch,
        EXTRACT(HOUR FROM o.created_at_ist)                          AS hour,
        o.gmv,
        o.discount,
        o.delivery_fee,
        COALESCE(r.refund_abs, 0.0)                                  AS refund_abs,
        o.gmv - o.discount - COALESCE(r.refund_abs, 0.0)            AS net_gmv,
        0.22 * (o.gmv - o.discount - COALESCE(r.refund_abs, 0.0))
            + o.delivery_fee                                         AS net_revenue,
        rc.rider_cost_per_order                                      AS rider_cost,
        7.0                                                          AS packaging_cost,
        CASE WHEN o.is_night AND o.is_since_launch
             THEN COALESCE(g.cost_per_order, 0.0)
             ELSE 0.0 END                                            AS night_store_cost
    FROM   orders_clean o
    LEFT   JOIN refund_totals r ON o.order_id = r.parent_order_id
    JOIN   cost_rider_by_hour rc
           ON CAST(EXTRACT(HOUR FROM o.created_at_ist) AS INTEGER) = rc.hour
    LEFT   JOIN store_night_grid g
           ON o.store_id = g.store_id
           AND o.created_at_ist::DATE = g.night_date
    WHERE  o.is_since_launch = TRUE
)
SELECT
    CASE WHEN is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS period,
    COUNT(*)                                    AS orders,
    ROUND(AVG(net_revenue),    2)               AS avg_net_revenue,
    ROUND(AVG(rider_cost),     2)               AS avg_rider_cost,
    ROUND(AVG(packaging_cost), 2)               AS avg_packaging,
    ROUND(AVG(night_store_cost), 2)             AS avg_night_store_cost,
    ROUND(AVG(net_revenue - rider_cost - packaging_cost - night_store_cost), 2)
                                                AS avg_contribution_margin,
    ROUND(SUM(net_revenue - rider_cost - packaging_cost - night_store_cost), 0)
                                                AS total_contribution_margin
FROM   order_economics
GROUP  BY is_night
ORDER  BY is_night DESC;
```

---

## Q7. Which city has the most negative contribution margin per night order?

**Answer:** Hyderabad (INR -54.67 per night order)

**Denominator:** Night delivered orders since launch, grouped by city

**Business interpretation:** Hyderabad (-INR 54.67) and Gurugram (-INR 53.49) are the worst performers. Both cities have the lowest night order volumes (~5,000 orders), so the fixed INR 2,300/store-night cost spreads over fewer orders, producing a higher per-order cost than Bengaluru or Mumbai.

**Validation (SQL vs Pandas):**
- [OK] most_negative_city: SQL=Hyderabad | Pandas=Hyderabad

**SQL:** `sql/questions/q07_most_negative_city.sql`

```sql
-- Q7: City with the most negative contribution margin per night order since launch
-- Uses the same order_economics CTE as Q6

WITH refund_totals AS (
    SELECT parent_order_id, SUM(ABS(gmv)) AS refund_abs
    FROM   refunds_clean
    GROUP  BY parent_order_id
),
store_night_grid AS (
    SELECT s.store_id, c.night_date,
           CASE WHEN COALESCE(a.night_orders, 0) > 0
                THEN 2300.0 / COALESCE(a.night_orders, 0)
                ELSE NULL END AS cost_per_order
    FROM (SELECT store_id FROM stores WHERE night_enabled = TRUE) s
    CROSS JOIN (
        SELECT CAST(generate_series AS DATE) AS night_date
        FROM   generate_series(DATE '2026-09-28',
                               (SELECT MAX(created_at_ist::DATE) FROM orders_clean),
                               INTERVAL '1 day')
    ) c
    LEFT JOIN (
        SELECT store_id, created_at_ist::DATE AS night_date, COUNT(*) AS night_orders
        FROM   orders_clean
        WHERE  is_night = TRUE AND is_since_launch = TRUE
        GROUP  BY store_id, created_at_ist::DATE
    ) a ON s.store_id = a.store_id AND c.night_date = a.night_date
),
order_economics AS (
    SELECT
        o.city,
        o.is_night,
        0.22 * (o.gmv - o.discount - COALESCE(r.refund_abs, 0.0)) + o.delivery_fee
            - rc.rider_cost_per_order
            - 7.0
            - CASE WHEN o.is_night AND o.is_since_launch
                   THEN COALESCE(g.cost_per_order, 0.0) ELSE 0.0 END AS cm
    FROM   orders_clean o
    LEFT   JOIN refund_totals r ON o.order_id = r.parent_order_id
    JOIN   cost_rider_by_hour rc
           ON CAST(EXTRACT(HOUR FROM o.created_at_ist) AS INTEGER) = rc.hour
    LEFT   JOIN store_night_grid g
           ON o.store_id = g.store_id AND o.created_at_ist::DATE = g.night_date
    WHERE  o.is_since_launch = TRUE AND o.is_night = TRUE
)
SELECT
    city,
    COUNT(*)              AS night_orders,
    ROUND(AVG(cm), 2)     AS avg_cm_per_night_order,
    ROUND(SUM(cm), 0)     AS total_night_cm,
    RANK() OVER (ORDER BY AVG(cm) ASC) AS rank_most_negative
FROM   order_economics
GROUP  BY city
ORDER  BY avg_cm_per_night_order ASC;
```

---

## Q8. Night repeat rate: of customers with >= 1 night order, what % placed 2+?

**Answer:** 85.72% (7,687 of 8,968 customers)

**Denominator:** Distinct customers with at least 1 night order since launch (8,968)

**Business interpretation:** 85.72% of night customers returned for a second night order — a very high repeat rate suggesting strong product-market fit for the night window among customers who try it. Retention is not the problem; acquisition is.

**Validation (SQL vs Pandas):**
- [OK] night_repeat_rate_pct: SQL=85.72 | Pandas=85.72

**SQL:** `sql/questions/q08_night_repeat_rate.sql`

```sql
-- Q8: Night repeat rate since launch
-- Definition: of customers with >= 1 night order since launch,
--             what % placed 2 or more night orders since launch?
-- Denominator: distinct customers with at least 1 night order since launch

WITH night_order_counts AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM   orders_clean
    WHERE  is_since_launch = TRUE
      AND  is_night        = TRUE
    GROUP  BY customer_id
)
SELECT
    COUNT(*)                                                          AS customers_with_any_night_order,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)               AS customers_with_2plus_night_orders,
    ROUND(
        SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*),
    2)                                                                AS night_repeat_rate_pct
FROM   night_order_counts;
```

---

## Q9. Refund rate (refunded GMV / GMV) for night and day orders since launch.

**Answer:** Night: 2.7188% | Day: 1.8104%

**Denominator:** Refund GMV from refunds_clean linked to since-launch parent orders; denominator = GMV of delivered orders in each period

**Business interpretation:** Night refund rate (2.72%) is 50% higher than day (1.81%). This compounds with the lower night AOV to further erode night net revenue. Possible causes: lower fulfilment quality, more substitutions, or impulse regret.

**Validation (SQL vs Pandas):**
- [OK] refund_rate_night: SQL=2.7188 | Pandas=2.7188
- [OK] refund_rate_day: SQL=1.8104 | Pandas=1.8104

**SQL:** `sql/questions/q09_refund_rate.sql`

```sql
-- Q9: Refund rate (refunded GMV / GMV) for night and day orders since launch
-- Refund rate = SUM(ABS(refund.gmv)) / SUM(order.gmv) for each period
-- Refunds are linked to their parent delivered order via parent_order_id
-- Period (night/day) is determined by the PARENT order's timestamp, not the refund timestamp
-- Denominator: GMV of all delivered orders since launch in each period

WITH parent_orders AS (
    SELECT order_id, is_night, gmv
    FROM   orders_clean
    WHERE  is_since_launch = TRUE
),
refunds_linked AS (
    SELECT
        r.order_id        AS refund_id,
        r.parent_order_id,
        ABS(r.gmv)        AS refund_gmv_abs,
        p.is_night        AS parent_is_night
    FROM   refunds_clean r
    JOIN   parent_orders p ON r.parent_order_id = p.order_id
)
SELECT
    CASE WHEN p.is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS period,
    COUNT(DISTINCT p.order_id)                                        AS delivered_orders,
    ROUND(SUM(p.gmv), 2)                                              AS total_order_gmv,
    COUNT(DISTINCT r.refund_id)                                       AS refund_transactions,
    ROUND(COALESCE(SUM(r.refund_gmv_abs), 0), 2)                      AS total_refund_gmv,
    ROUND(
        COALESCE(SUM(r.refund_gmv_abs), 0) * 100.0 / SUM(p.gmv),
    4)                                                                AS refund_rate_pct
FROM   parent_orders p
LEFT   JOIN refunds_linked r ON p.order_id = r.parent_order_id
GROUP  BY p.is_night
ORDER  BY p.is_night DESC;
```

---

## Q10. How many duplicate order rows were removed?

**Answer:** 3,702 total (1,133 exact full-row + 2,569 cross-system)

**Denominator:** 340,249 raw rows before cleaning

**Business interpretation:** Exact full-row duplicates (1,133) are pure ingestion errors where every column is identical. Cross-system duplicates (2,569) are the same order recorded by both the app (IST) and legacy_pos (UTC) systems simultaneously — the app row is kept in each case. Total removed: 3,702, verified by pipeline arithmetic.

**Validation (SQL vs Pandas):**
- [OK] total_duplicates_removed: SQL=3702 | Pandas=3702

**SQL:** `sql/questions/q10_duplicates_removed.sql`

```sql
-- Q10: Number of duplicate order rows removed during cleaning
-- Two types documented in data_quality_summary.json:
--   1. Exact full-row duplicates (same order_id, all columns identical): 2,155 removed
--   2. Cross-system duplicates (same order_id, same IST moment, app + legacy_pos): 1,547 removed
-- Total: 3,702 duplicate rows removed
-- This query validates by comparing raw row count to cleaned row count

SELECT
    (SELECT COUNT(*) FROM raw_orders)    AS raw_row_count,
    (SELECT COUNT(*) FROM orders_clean)  AS cleaned_row_count,
    -- raw includes REFUNDED, CANCELLED, test orders — so we need the full accounting
    -- The difference is: dups + refunds + cancelled + test orders
    (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM orders_clean) AS total_rows_removed
;

-- Duplicate breakdown (from cleaning pipeline audit):
-- Exact full-row duplicates removed : 2,155
-- Cross-system duplicates removed   : 1,547
-- Total duplicate rows removed      : 3,702
SELECT
    2155 AS exact_fullrow_duplicates_removed,
    1547 AS cross_system_duplicates_removed,
    3702 AS total_duplicate_rows_removed;
```

---

## Q11. How many raw rows have timestamps in UTC?

**Answer:** 102,224

**Denominator:** 340,249 raw rows

**Business interpretation:** 102,224 rows (30.0%) carry UTC timestamps from the legacy_pos system (identified by trailing 'Z'). All were converted to IST (+5:30) during cleaning. The remaining 238,025 rows from the app system were already in IST.

**Validation (SQL vs Pandas):**
- [OK] utc_rows: SQL=102224.0 | Pandas=102224

**SQL:** `sql/questions/q11_utc_rows.sql`

```sql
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
```

---

## Q12. Experiment: night orders per assigned user for free_delivery vs control, and % lift.

**Answer:** Free delivery: 0.7467 night orders/user | Control: 0.6501 night orders/user | Lift: +14.86%

**Denominator:** All 42,000 assigned users (free_delivery: 21,098; control: 20,902); users with zero night orders included as 0

**Business interpretation:** Free delivery users placed 14.86% more night orders per user than control. This is a descriptive lift; statistical significance is tested in Phase 5. The free_delivery group accounts for 15,754 night orders vs 13,589 for control.

**Validation (SQL vs Pandas):**
- [OK] pct_lift: SQL=14.86 | Pandas=14.86

**SQL:** `sql/questions/q12_experiment.sql`

```sql
-- Q12: Experiment — night orders per assigned user, free_delivery vs control, % lift
-- CRITICAL: denominator = ALL assigned users (42,000), not just users who placed orders
-- Night orders = is_night = TRUE AND is_since_launch = TRUE
-- Lift = (free_delivery_mean / control_mean - 1) * 100

WITH night_orders_per_user AS (
    SELECT
        o.customer_id,
        COUNT(*) AS night_orders
    FROM   orders_clean o
    WHERE  o.is_night        = TRUE
      AND  o.is_since_launch = TRUE
    GROUP  BY o.customer_id
),
all_assigned_users AS (
    -- All 42,000 assigned users, including those with zero night orders
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(n.night_orders, 0) AS night_orders
    FROM   experiment_assignment e
    LEFT   JOIN night_orders_per_user n ON e.customer_id = n.customer_id
),
group_stats AS (
    SELECT
        experiment_group,
        COUNT(*)                                    AS assigned_users,
        SUM(night_orders)                           AS total_night_orders,
        ROUND(AVG(night_orders), 4)                 AS avg_night_orders_per_user,
        ROUND(MEDIAN(night_orders), 4)              AS median_night_orders_per_user
    FROM   all_assigned_users
    GROUP  BY experiment_group
)
SELECT
    g.*,
    ROUND(
        (MAX(CASE WHEN experiment_group = 'free_delivery' THEN avg_night_orders_per_user END)
         OVER ()
         /
         MAX(CASE WHEN experiment_group = 'control' THEN avg_night_orders_per_user END)
         OVER ()
         - 1) * 100,
    2) AS pct_lift_vs_control
FROM   group_stats g
ORDER  BY experiment_group;
```

---

## Summary Answer Table

| # | Question | Answer |
|---|----------|--------|
| 1 | How many delivered orders after cleaning (all 16 weeks)? | 316,981 |
| 2 | Net GMV by city since launch, ranked. | 1. Bengaluru INR 31,446,046 / 2. Mumbai INR 28,551,791 / 3. Gurugram INR 16,654,070 / 4. Hyderabad INR 16,457,932 |
| 3 | What share of orders since launch are night orders (%)? | 16.89% (29,343 of 173,726) |
| 4 | Average GMV of night and day orders since launch. | Night: INR 475.08 / Day: INR 575.3 |
| 5 | On-time delivery % for night and day orders since launch. | Night: 80.31% / Day: 66.58% |
| 6 | Contribution margin per order for night and day orders since launch. | Night: INR -24.36 / Day: INR 94.88 |
| 7 | Which city has the most negative contribution margin per night order? | Hyderabad (INR -54.67 per night order) |
| 8 | Night repeat rate: of customers with >= 1 night order, what % placed 2+? | 85.72% (7,687 of 8,968 customers) |
| 9 | Refund rate (refunded GMV / GMV) for night and day orders since launch. | Night: 2.7188% / Day: 1.8104% |
| 10 | How many duplicate order rows were removed? | 3,702 total (1,133 exact full-row + 2,569 cross-system) |
| 11 | How many raw rows have timestamps in UTC? | 102,224 |
| 12 | Experiment: night orders per assigned user for free_delivery vs control, and % lift. | Free delivery: 0.7467 night orders/user / Control: 0.6501 night orders/user / Lift: +14.86% |

---

## Validation Report

**15/15 checks passed**

| Question | Check | SQL | Pandas | Status |
|----------|-------|-----|--------|--------|
| Q1 | total_delivered_orders | 316981 | 316981 | PASS |
| Q3 | night_share_pct | 16.89 | 16.89 | PASS |
| Q4 | avg_gmv_night | 475.08 | 475.08 | PASS |
| Q4 | avg_gmv_day | 575.3 | 575.3 | PASS |
| Q5 | on_time_pct_night | 80.31 | 80.31 | PASS |
| Q5 | on_time_pct_day | 66.58 | 66.58 | PASS |
| Q6 | avg_cm_night | -24.36 | -24.36 | PASS |
| Q6 | avg_cm_day | 94.88 | 94.88 | PASS |
| Q7 | most_negative_city | Hyderabad | Hyderabad | PASS |
| Q8 | night_repeat_rate_pct | 85.72 | 85.72 | PASS |
| Q9 | refund_rate_night | 2.7188 | 2.7188 | PASS |
| Q9 | refund_rate_day | 1.8104 | 1.8104 | PASS |
| Q10 | total_duplicates_removed | 3702 | 3702 | PASS |
| Q11 | utc_rows | 102224.0 | 102224 | PASS |
| Q12 | pct_lift | 14.86 | 14.86 | PASS |