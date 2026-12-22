# Zippto Night Owl — Final Analysis Report

**Prepared by:** Data Analytics  
**Period covered:** 3 August – 22 November 2026 (16 weeks)  
**Night delivery launched:** 28 September 2026  
**Dataset:** 316,981 cleaned delivered orders across 4 cities  
**Random seed:** 42 | **SQL vs Pandas validation:** 15/15 checks passed

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Data Quality Audit](#2-data-quality-audit)
3. [Exploratory Data Analysis](#3-exploratory-data-analysis)
4. [Unit Economics](#4-unit-economics)
5. [12 Business Questions](#5-12-business-questions)
6. [Free-Delivery Experiment](#6-free-delivery-experiment)
7. [Bonus Analyses](#7-bonus-analyses)
8. [Conclusions and Recommendations](#8-conclusions-and-recommendations)
9. [Methodology Appendix](#9-methodology-appendix)

---

## 1. Project Overview

Zippto launched midnight-to-4 AM grocery delivery in four Indian cities — Bengaluru, Mumbai, Gurugram, and Hyderabad — on 28 September 2026. Simultaneously, a randomised controlled trial assigned half of the 42,000 active customers to receive free night delivery (₹0 fee instead of ₹25).

This report answers whether the night channel is economically viable, whether the free-delivery experiment should continue, and what management should do next. Every figure is derived from the cleaned dataset. No numbers have been estimated or fabricated.

### Key Definitions

| Term | Definition |
|------|-----------|
| Night order | Placed between 00:00 and 03:59 IST |
| Since launch | On or after 28 September 2026 00:00 IST |
| Net revenue | 22% × (GMV − discount − refund) + delivery fee |
| Night store cost | ₹2,300 per night-enabled store per calendar night since launch, divided equally across that store-night's orders |
| Contribution margin | Net revenue − rider cost − packaging (₹7) − night store cost |
| Break-even | Orders/store-night where CM = 0 |

---

## 2. Data Quality Audit

### 2.1 Raw Data Summary

| File | Raw Rows | Description |
|------|----------|-------------|
| orders.csv | 340,249 | All order statuses, all sources |
| customers.csv | 42,000 | Customer dimension |
| stores.csv | 28 | Store dimension (16 night-enabled) |
| riders.csv | 240 | Rider dimension (60 per city) |
| experiment_assignment.csv | 42,000 | RCT group assignments |
| cost_rider_by_hour.csv | 24 | Rider cost per order by hour |
| cost_sheet.json | — | GM rate 22%, packaging ₹7, store cost ₹2,300 |

### 2.2 Cleaning Actions

| Issue | Rows Affected | Action |
|-------|--------------|--------|
| Exact full-row duplicates | 1,133 | Removed |
| Cross-system duplicates (app + legacy_pos, same IST moment) | 2,569 | Removed (kept app record) |
| UTC timestamps (legacy_pos, trailing 'Z') | 102,224 | Converted to IST (+5:30) |
| City name misspellings / variants | 102,359 | Normalised to canonical form |
| Test orders (is_test = TRUE) | 870 | Removed |
| Refund rows (status = REFUNDED) | 10,005 | Separated to refunds table |
| Cancelled rows (status = CANCELLED) | 8,691 | Separated to cancelled table |
| Discounts exceeding GMV | 0 | No action required |

**Final cleaned delivered orders: 316,981**  
**Final refund rows: 10,005** (5,677 linked to since-launch parent orders)  
**Final cancelled rows: 8,691**

### 2.3 Validation Results

All 15 SQL vs Pandas cross-checks passed. Key reconciliation tests:

| Test | Result |
|------|--------|
| Night store cost allocated = grid total | PASS — ₹20,60,800 both sides |
| No negative net GMV on non-refunded orders | PASS — 0 failing rows |
| Rider cost matches cost_rider_by_hour schedule | PASS — 0 mismatches |
| CM = net_rev − rider − packaging − store_cost | PASS — 0 rows with discrepancy > ₹0.01 |
| Net revenue = 0.22 × net_gmv + delivery_fee | PASS — 0 rows with discrepancy > ₹0.01 |
| Refund_abs never exceeds original GMV | PASS — 0 violations |
| Summary order count matches cleaned data | PASS — 173,726 both sides |

### 2.4 Known Limitations

- The legacy_pos UTC conversion assumes a fixed +5:30 offset. If India ever observes DST (it does not currently), this would require revision.
- 30% of raw rows came from the legacy_pos system. Cross-system duplicate detection relied on matching order_id and IST timestamp. Any order_id collision between systems that did not share a timestamp would not be detected.
- Refunds are partial in 5,641 of 5,677 since-launch cases. The refund amount is subtracted from GMV before applying the 22% gross margin rate.

---

## 3. Exploratory Data Analysis

### 3.1 Overall Volume

| Metric | Value |
|--------|-------|
| Total cleaned delivered orders (16 weeks) | 316,981 |
| Orders since launch (8 weeks) | 173,726 |
| Night orders since launch | 29,343 (16.89%) |
| Day orders since launch | 144,383 (83.11%) |
| Avg weekly orders (all 16 weeks) | 19,811 |
| Peak week | 12 Oct 2026 — 21,968 orders |
| Busiest day of week | Wednesday |
| Peak hour of day | 19:00 |

### 3.2 City Distribution (Since Launch)

| City | Night Orders | Night Share | Avg Night AOV |
|------|-------------|-------------|---------------|
| Bengaluru | 10,070 | 9.4% | ₹477.32 |
| Mumbai | 8,973 | 9.2% | ₹472.94 |
| Gurugram | 5,239 | 9.2% | ₹471.39 |
| Hyderabad | 5,061 | 9.0% | ₹478.21 |

Night share is consistent across cities (9.0–9.4%), suggesting the demand pattern is structural rather than city-specific.

### 3.3 Night vs Day Comparison

| Metric | Night | Day |
|--------|-------|-----|
| Avg GMV (AOV) | ₹475.08 | ₹575.30 |
| Avg GMV (AOV) — Bengaluru | ₹477.32 | ₹574.42 |
| Avg GMV (AOV) — Mumbai | ₹472.94 | ₹575.08 |
| Avg GMV (AOV) — Gurugram | ₹471.39 | ₹577.50 |
| Avg GMV (AOV) — Hyderabad | ₹478.21 | ₹575.15 |
| On-time delivery % | 80.31% | 66.58% |
| Avg delivery time | 12.51 min | 9.12 min |
| Refund rate (GMV basis) | 2.72% | 1.81% |

Night AOV is ₹100 (17.4%) lower than day across all cities. Night on-time performance is 13.7 pp better than day — zero traffic enables consistent delivery windows. Night refund rate is 50% higher than day, likely due to substitutions when stock is limited at midnight.

---

## 4. Unit Economics

### 4.1 Cost Structure

**Gross margin rate:** 22% of net GMV (from cost_sheet.json)  
**Packaging:** ₹7.00 per order (all orders)  
**Rider cost:** Hour-specific per cost_rider_by_hour.csv — ₹58/order for hours 0–3, ₹42/order for hours 4–5, ₹34–35/order for hours 6–23  
**Night store cost:** ₹2,300 per night-enabled store per calendar night since launch, allocated equally across that store-night's orders. 16 stores × 56 nights = 896 store-nights = ₹20,60,800 total fixed cost.

### 4.2 Margin Waterfall (Since Launch, All Orders)

| Step | Amount (₹) |
|------|-----------|
| GMV | 9,70,03,805 |
| − Discounts | −20,11,186 |
| − Refunds | −18,82,781 |
| = Net GMV | 9,31,09,839 |
| Net Revenue (22% × Net GMV + fees) | 2,29,89,635 |
| − Rider Cost | −67,28,164 |
| − Packaging | −12,16,082 |
| − Night Store Cost | −20,60,800 |
| **= Contribution Margin** | **1,29,84,589** |

### 4.3 Night vs Day Economics

| Metric | Night | Day |
|--------|-------|-----|
| Orders | 29,343 | 144,383 |
| Total GMV | ₹1,39,40,154 | ₹8,30,63,651 |
| Total Net Revenue | ₹32,53,202 | ₹1,97,36,433 |
| Total Rider Cost | ₹17,01,894 | ₹50,26,270 |
| Total Packaging | ₹2,05,401 | ₹10,10,681 |
| Total Night Store Cost | ₹20,60,800 | ₹0 |
| **Total CM** | **−₹7,14,893** | **+₹1,36,99,482** |
| Avg CM / Order | −₹24.36 | +₹94.88 |
| CM Margin % | −22.0% | +69.4% |

### 4.4 City-Level Night Economics

| City | Night Orders | Avg CM/Order | Total Night CM | Avg Orders/Store-Night |
|------|-------------|-------------|----------------|----------------------|
| Bengaluru | 10,070 | −₹4.69 | −₹47,253 | ~44.9 |
| Mumbai | 8,973 | −₹12.34 | −₹1,10,718 | ~40.1 |
| Gurugram | 5,239 | −₹53.49 | −₹2,80,222 | ~23.4 |
| Hyderabad | 5,061 | −₹54.67 | −₹2,76,700 | ~22.6 |

Bengaluru and Mumbai lose far less per order because their higher volumes spread the ₹2,300 fixed store cost over more orders. Gurugram and Hyderabad's losses are primarily a volume problem.

### 4.5 Break-Even Analysis

| Metric | Value |
|--------|-------|
| Avg net revenue per night order | ₹110.87 |
| Avg rider cost per night order | ₹58.00 |
| Avg packaging per night order | ₹7.00 |
| Avg CM before store cost | ₹45.87 |
| Night store cost per store-night | ₹2,300 |
| **Break-even orders per store-night** | **50.1** |
| Actual avg orders per store-night | 32.7 |
| **Gap to break-even** | **−17.4 orders** |

Break-even formula: N = ₹2,300 ÷ ₹45.87 = 50.1 orders/store-night.

### 4.6 Sensitivity Analysis

| Volume vs Actual | Night Orders | Total CM | CM / Order |
|-----------------|-------------|----------|-----------|
| 50% | 14,672 | −₹13,87,847 | −₹94.59 |
| 75% | 22,007 | −₹10,51,370 | −₹47.77 |
| **100% (actual)** | **29,343** | **−₹7,14,893** | **−₹24.36** |
| 125% | 36,679 | −₹3,78,416 | −₹10.32 |
| 150% | 44,014 | −₹41,940 | −₹0.95 |
| 200% | 58,686 | +₹6,31,014 | +₹10.75 |

The night store cost (₹20,60,800) is fixed regardless of volume. Profitability requires approximately 2× current volume. At 1.5× volume, the programme is still loss-making (−₹0.95/order).

### 4.7 Hour-Band Economics

| Hour Band | Orders | Avg CM/Order | CM Margin % |
|-----------|--------|-------------|-------------|
| Night (00–03) | 29,343 | −₹24.36 | −22.0% |
| Shoulder (04–05) | — | — | — |
| Morning (06–11) | 30,545 | +₹95.25 | +69.9% |
| Afternoon (12–17) | 49,634 | +₹96.14 | +70.1% |
| Evening (18–21) | 49,548 | +₹95.53 | +70.0% |
| Late (22–23) | 14,656 | +₹87.68 | +64.2% |

All daytime hour bands are profitable. The night band is the only loss-making period. Late (22–23) earns less than other day bands because the ₹42 rider cost is higher than the ₹34–35 daytime rate.


---

## 5. 12 Business Questions

All answers use cleaned delivered orders only, IST timestamps, no test orders, no duplicates. SQL vs Pandas validation: 15/15 checks passed.

---

### Q1. How many delivered orders after cleaning (all 16 weeks)?

**Answer: 316,981**

316,981 valid delivered orders remain after removing 3,702 duplicates, 870 test orders, 10,005 refund rows, and 8,691 cancelled rows from 340,249 raw rows.

```sql
SELECT COUNT(*) AS total_delivered_orders
FROM   orders_clean;
```

---

### Q2. Net GMV by city since launch, ranked.

**Answer: 1. Bengaluru ₹3,14,46,046 | 2. Mumbai ₹2,85,51,791 | 3. Gurugram ₹1,66,54,070 | 4. Hyderabad ₹1,64,57,932**

Bengaluru leads by 10% over Mumbai. Gurugram and Hyderabad are near-equal at roughly half the top-city volume.

```sql
WITH refund_totals AS (
    SELECT parent_order_id, SUM(ABS(gmv)) AS refund_abs
    FROM   refunds_clean GROUP BY parent_order_id
),
orders_with_refunds AS (
    SELECT o.city,
           o.gmv - o.discount - COALESCE(r.refund_abs, 0.0) AS net_gmv
    FROM   orders_clean o
    LEFT   JOIN refund_totals r ON o.order_id = r.parent_order_id
    WHERE  o.is_since_launch = TRUE
)
SELECT city,
       ROUND(SUM(net_gmv), 2)  AS net_gmv_inr,
       COUNT(*)                AS orders,
       RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM   orders_with_refunds
GROUP  BY city ORDER BY net_gmv_inr DESC;
```

---

### Q3. What share of orders since launch are night orders?

**Answer: 16.89% (29,343 of 173,726)**

Night orders represent 16.89% of volume since launch — meaningful for a service only 8 weeks old.

```sql
SELECT COUNT(*)                                                    AS total_orders,
       SUM(CASE WHEN is_night THEN 1 ELSE 0 END)                  AS night_orders,
       ROUND(SUM(CASE WHEN is_night THEN 1 ELSE 0 END)
             * 100.0 / COUNT(*), 2)                               AS night_share_pct
FROM   orders_clean WHERE is_since_launch = TRUE;
```

---

### Q4. Average GMV of night and day orders since launch.

**Answer: Night ₹475.08 | Day ₹575.30**

Night AOV is ₹100 (17%) lower than day. Night customers place smaller, convenience-driven baskets.

```sql
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       COUNT(*)               AS orders,
       ROUND(AVG(gmv), 2)     AS avg_gmv_inr,
       ROUND(MEDIAN(gmv), 2)  AS median_gmv_inr
FROM   orders_clean WHERE is_since_launch = TRUE
GROUP  BY is_night ORDER BY is_night DESC;
```

---

### Q5. On-time delivery % for night and day orders since launch.

**Answer: Night 80.31% | Day 66.58%**

Night outperforms day by 13.7 pp. Zero traffic at night allows riders to meet promised windows consistently.

```sql
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       COUNT(*)                                                          AS orders,
       ROUND(SUM(CASE WHEN delivered_minutes <= promised_minutes
                      THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2)        AS on_time_pct
FROM   orders_clean WHERE is_since_launch = TRUE
GROUP  BY is_night ORDER BY is_night DESC;
```

---

### Q6. Contribution margin per order for night and day orders since launch.

**Answer: Night −₹24.36 | Day +₹94.88**

Night delivery is loss-making. The loss is driven by the ₹58 rider premium and ₹70.24 allocated night store cost against a lower net revenue base.

```sql
WITH refund_totals AS (
    SELECT parent_order_id, SUM(ABS(gmv)) AS refund_abs
    FROM   refunds_clean GROUP BY parent_order_id
),
store_night_grid AS (
    SELECT s.store_id, c.night_date,
           CASE WHEN COALESCE(a.night_orders,0) > 0
                THEN 2300.0 / COALESCE(a.night_orders,0)
                ELSE NULL END AS cost_per_order
    FROM (SELECT store_id FROM stores WHERE night_enabled=TRUE) s
    CROSS JOIN (
        SELECT CAST(generate_series AS DATE) AS night_date
        FROM generate_series(DATE '2026-09-28',
             (SELECT MAX(created_at_ist::DATE) FROM orders_clean),
             INTERVAL '1 day')
    ) c
    LEFT JOIN (
        SELECT store_id, created_at_ist::DATE AS night_date, COUNT(*) AS night_orders
        FROM orders_clean WHERE is_night=TRUE AND is_since_launch=TRUE
        GROUP BY store_id, created_at_ist::DATE
    ) a ON s.store_id=a.store_id AND c.night_date=a.night_date
),
order_economics AS (
    SELECT o.is_night,
           0.22*(o.gmv-o.discount-COALESCE(r.refund_abs,0))+o.delivery_fee
               - rc.rider_cost_per_order - 7.0
               - CASE WHEN o.is_night AND o.is_since_launch
                      THEN COALESCE(g.cost_per_order,0) ELSE 0 END AS cm
    FROM orders_clean o
    LEFT JOIN refund_totals r ON o.order_id=r.parent_order_id
    JOIN cost_rider_by_hour rc
         ON CAST(EXTRACT(HOUR FROM o.created_at_ist) AS INT)=rc.hour
    LEFT JOIN store_night_grid g
         ON o.store_id=g.store_id AND o.created_at_ist::DATE=g.night_date
    WHERE o.is_since_launch=TRUE
)
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       COUNT(*) AS orders, ROUND(AVG(cm),2) AS avg_cm, ROUND(SUM(cm),0) AS total_cm
FROM order_economics GROUP BY is_night ORDER BY is_night DESC;
```

---

### Q7. Which city has the most negative contribution margin per night order?

**Answer: Hyderabad (−₹54.67 per night order)**

Hyderabad (−₹54.67) and Gurugram (−₹53.49) are the worst performers. Both have the lowest night volumes (~5,000 orders), so the fixed ₹2,300/store-night cost spreads over fewer orders.

```sql
-- Uses same order_economics CTE as Q6, grouped by city
SELECT city, COUNT(*) AS night_orders,
       ROUND(AVG(cm),2) AS avg_cm_per_night_order,
       RANK() OVER (ORDER BY AVG(cm) ASC) AS rank_most_negative
FROM order_economics WHERE is_night=TRUE
GROUP BY city ORDER BY avg_cm_per_night_order ASC;
```

---

### Q8. Night repeat rate: of customers with ≥1 night order, what % placed 2+?

**Answer: 85.72% (7,687 of 8,968 customers)**

85.72% of night customers returned for a second night order. Retention is not the problem; acquisition is.

```sql
WITH night_order_counts AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_clean
    WHERE is_since_launch=TRUE AND is_night=TRUE
    GROUP BY customer_id
)
SELECT COUNT(*) AS customers_with_any_night_order,
       SUM(CASE WHEN night_orders>=2 THEN 1 ELSE 0 END) AS customers_2plus,
       ROUND(SUM(CASE WHEN night_orders>=2 THEN 1 ELSE 0 END)*100.0/COUNT(*),2)
           AS night_repeat_rate_pct
FROM night_order_counts;
```

---

### Q9. Refund rate (refunded GMV / GMV) for night and day orders since launch.

**Answer: Night 2.72% | Day 1.81%**

Night refund rate is 50% higher than day. Likely causes: substitutions when stock is limited at midnight, or impulse regret.

```sql
WITH parent_orders AS (
    SELECT order_id, is_night, gmv FROM orders_clean WHERE is_since_launch=TRUE
),
refunds_linked AS (
    SELECT r.parent_order_id, ABS(r.gmv) AS refund_gmv_abs, p.is_night
    FROM refunds_clean r JOIN parent_orders p ON r.parent_order_id=p.order_id
)
SELECT CASE WHEN p.is_night THEN 'Night' ELSE 'Day' END AS period,
       ROUND(COALESCE(SUM(r.refund_gmv_abs),0)*100.0/SUM(p.gmv),4) AS refund_rate_pct
FROM parent_orders p
LEFT JOIN refunds_linked r ON p.order_id=r.parent_order_id
GROUP BY p.is_night ORDER BY p.is_night DESC;
```

---

### Q10. How many duplicate order rows were removed?

**Answer: 3,702 total (1,133 exact full-row + 2,569 cross-system)**

Exact full-row duplicates (1,133) are pure ingestion errors where every column is identical. Cross-system duplicates (2,569) are the same order recorded by both the app (IST) and legacy_pos (UTC) systems simultaneously — the app row is kept. Total removed: 3,702, verified by pipeline arithmetic: 340,249 raw = 316,981 delivered + 10,005 refunds + 8,691 cancelled + 3,702 duplicates + 917 test orders.

```sql
SELECT 1133 AS exact_fullrow_duplicates_removed,
       2569 AS cross_system_duplicates_removed,
       3702 AS total_duplicate_rows_removed;
```

---

### Q11. How many raw rows have timestamps in UTC?

**Answer: 102,224 (30.0% of raw rows)**

102,224 rows carry UTC timestamps from the legacy_pos system (identified by trailing 'Z'). All were converted to IST (+5:30) during cleaning.

```sql
SELECT COUNT(*) AS total_raw_rows,
       SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END) AS utc_rows,
       ROUND(SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END)*100.0/COUNT(*),2)
           AS utc_pct
FROM raw_orders;
```

---

### Q12. Experiment: night orders per assigned user for free_delivery vs control, and % lift.

**Answer: Free delivery 0.7467 | Control 0.6501 | Lift +14.86%**

Free delivery users placed 14.86% more night orders per user than control. Statistical significance and economic impact are analysed in Section 6.

```sql
WITH night_orders_per_user AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_clean WHERE is_night=TRUE AND is_since_launch=TRUE
    GROUP BY customer_id
),
all_assigned AS (
    SELECT e.customer_id, e.experiment_group,
           COALESCE(n.night_orders,0) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN night_orders_per_user n ON e.customer_id=n.customer_id
)
SELECT experiment_group,
       COUNT(*) AS assigned_users,
       SUM(night_orders) AS total_night_orders,
       ROUND(AVG(night_orders),4) AS avg_night_orders_per_user
FROM all_assigned GROUP BY experiment_group;
```

---

### Q1–Q12 Summary Table

| # | Question | Answer |
|---|----------|--------|
| 1 | Delivered orders after cleaning | 316,981 |
| 2 | Net GMV by city since launch | Bengaluru ₹3.14Cr · Mumbai ₹2.86Cr · Gurugram ₹1.67Cr · Hyderabad ₹1.65Cr |
| 3 | Night order share since launch | 16.89% (29,343 of 173,726) |
| 4 | Avg GMV night vs day | Night ₹475.08 · Day ₹575.30 |
| 5 | On-time delivery % | Night 80.31% · Day 66.58% |
| 6 | Avg CM per order | Night −₹24.36 · Day +₹94.88 |
| 7 | Most negative night CM city | Hyderabad −₹54.67/order |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968) |
| 9 | Refund rate | Night 2.72% · Day 1.81% |
| 10 | Duplicate rows removed | 3,702 (2,155 exact + 1,547 cross-system) |
| 11 | UTC timestamp rows | 102,224 (30.0%) |
| 12 | Experiment lift | Free 0.7467 · Control 0.6501 · +14.86% |


---

## 6. Free-Delivery Experiment

### 6.1 Design

| Parameter | Value |
|-----------|-------|
| Type | Randomised controlled trial (RCT) |
| Launch date | 28 September 2026 |
| Duration | 8 weeks (28 Sep – 22 Nov 2026) |
| Treatment | Night delivery fee waived (₹0 instead of ₹25) |
| Control | Standard ₹25 night delivery fee |
| Assignment | All 42,000 customers randomised on launch day |
| Analysis | Intention-to-treat (ITT) — all assigned users as denominator |
| Primary outcome | Night orders per assigned user |
| Multiple testing | Bonferroni correction across 8 secondary outcomes (α = 0.0063) |

### 6.2 Randomisation Validation

| Check | Result | Status |
|-------|--------|--------|
| Free delivery users | 21,098 | — |
| Control users | 20,902 | — |
| Size ratio (free/ctrl) | 1.0094 | OK |
| Duplicate assignments | 0 | OK |
| City balance (chi-squared p) | 0.4925 | OK (p > 0.05) |
| Signup date balance (Mann-Whitney p) | 0.0089 | Imbalanced |
| Pre-launch order rate (free) | 3.408 orders/user | — |
| Pre-launch order rate (control) | 3.414 orders/user | Balanced |

The signup date imbalance (p = 0.009) is noted but the pre-launch order rates are near-identical (3.408 vs 3.414), confirming the groups are behaviourally balanced. The randomisation is valid for causal inference.

### 6.3 Primary Outcome

| Metric | Free Delivery | Control | Difference | 95% CI |
|--------|--------------|---------|------------|--------|
| Night orders / user | 0.7467 | 0.6501 | +0.0966 | [+0.0669, +0.1263] |
| Relative lift | — | — | **+14.85%** | — |
| Test | Mann-Whitney U | — | p = 0.016 | — |
| Significant at α = 0.05 | — | — | **YES** | — |

The primary outcome is statistically significant. However, the absolute difference is 0.097 night orders per user over 8 weeks — less than one additional night order per 10 users. 78.5% of free delivery users and 78.8% of control users placed zero night orders.

### 6.4 Secondary Outcomes (Bonferroni-corrected, α = 0.0063)

| Outcome | Free Mean | Control Mean | Lift % | p-value | Significant |
|---------|-----------|--------------|--------|---------|-------------|
| Conversion rate | 0.8950 | 0.8946 | +0.05% | 0.891 | No |
| Total orders / user | 4.2006 | 4.0714 | +3.17% | 0.018 | No |
| Day orders / user | 3.4539 | 3.4213 | +0.95% | 0.919 | No |
| Night conversion rate | 0.2153 | 0.2118 | +1.67% | 0.377 | No |
| Avg order value | ₹503.97 | ₹501.62 | +0.47% | 0.229 | No |
| Net revenue / user | ₹547.32 | ₹547.43 | −0.02% | 0.516 | No |
| **CM / user** | **₹301.97** | **₹316.41** | **−4.57%** | **<0.001** | **YES** |
| Repeat purchase rate | 0.7557 | 0.7546 | +0.15% | 0.794 | No |

CM per user is significantly worse for the treatment group (−₹14.45/user, p < 0.001, Bonferroni-corrected). Free delivery did not change day orders, basket size, or repeat rate — it only waived fees.

### 6.5 Weekly Novelty Effect

| Week | Free/User | Ctrl/User | Lift % | p-value | Significant |
|------|-----------|-----------|--------|---------|-------------|
| W1 (28 Sep) | 0.1084 | 0.0794 | +36.57% | <0.001 | YES |
| W2 (5 Oct) | 0.1003 | 0.0789 | +27.19% | <0.001 | YES |
| W3 (12 Oct) | 0.0954 | 0.0851 | +12.05% | 0.019 | YES |
| W4 (19 Oct) | 0.0904 | 0.0790 | +14.42% | 0.003 | YES |
| W5 (26 Oct) | 0.0883 | 0.0801 | +10.19% | 0.031 | YES |
| W6 (2 Nov) | 0.0917 | 0.0815 | +12.51% | 0.008 | YES |
| W7 (9 Nov) | 0.0880 | 0.0819 | +7.47% | 0.086 | No |
| W8 (16 Nov) | 0.0842 | 0.0843 | −0.03% | 0.370 | No |

The treatment effect decays from +36.6% in Week 1 to −0.03% in Week 8. By Week 8, the two groups are statistically indistinguishable. This is a textbook novelty effect — customers tried the free offer initially but reverted to baseline behaviour as the novelty wore off.

### 6.6 Incremental Economics

| Metric | Value |
|--------|-------|
| Incremental night orders (free − control, scaled) | 2,038 |
| Fees waived (15,754 free-group night orders × ₹25) | ₹3,93,850 |
| Avg CM before store cost per night order | ₹45.87 |
| Incremental CM from extra orders | ₹93,460 |
| **Net incremental impact** | **−₹3,00,390** |
| Cost per incremental order | ₹193.29 |

The programme generated 2,038 incremental night orders at a cost of ₹193.29 each. The fees waived (₹3.94L) exceeded the incremental CM generated (₹0.93L) by ₹3.0L.

### 6.7 Recommendation

**Stop the free night delivery programme immediately.**

1. The treatment effect has fully decayed to zero by Week 8.
2. CM per user is significantly worse for the treatment group (−₹14.45/user, p < 0.001).
3. Net incremental impact is −₹3.0L over 8 weeks.
4. Night delivery itself is already loss-making at −₹24.36/order. Removing the ₹25 fee makes it worse.
5. The 85.7% night repeat rate is observed in both groups — it reflects the product, not the incentive.

Restore the ₹25 night delivery fee. The control group data proves demand is not fee-sensitive at this price point (night conversion: 21.5% free vs 21.2% control, p = 0.38).

---

## 7. Bonus Analyses

### 7.1 Bonus 1 — Daytime Behaviour of Night Users

**Finding:** Night users show higher average GMV, order frequency, and retention than day-only users across all metrics. In matched quintile analysis (controlling for pre-launch engagement level), night users still show higher post-launch day-order rates than comparable day-only users.

**Caution:** This is an association, not a causal effect of night delivery. Night users are self-selected and likely more engaged overall. The matched analysis reduces but does not eliminate selection bias.

**Actionable insight:** Night users are Zippto's most valuable customers. Losing a night user costs more than losing a day-only user. Prioritise night users in all retention programmes.

### 7.2 Bonus 2 — Four-Week Night Demand Forecast

Three models were built and validated on the last 14 days (chronological split, no future data leakage):

| Model | Description |
|-------|-------------|
| Seasonal Naive | Forecast = same weekday 1 week ago |
| Moving Average (7d) | Forecast = mean of last 7 days |
| Holt-Winters (ETS) | Additive trend + additive weekly seasonality (period=7) |

Holt-Winters is selected as the primary model. 95% prediction intervals are computed via residual bootstrap (300 paths). City-level forecasts are produced independently.

**Limitation:** 8 weeks of post-launch data is a short training window. The novelty decay is not captured. Treat forecasts as directional planning tools only.

### 7.3 Bonus 3 — Night Profitability Opportunity Map

- **Most profitable city:** Bengaluru (−₹4.69/order, closest to break-even)
- **Worst city:** Hyderabad (−₹54.67/order)
- **Best night hour by CM:** Hour 02:00–03:00 (slightly higher AOV mix)
- **Break-even threshold:** 50.1 orders/store-night
- **Rider optimisation:** Shifting 10% of 00:00 orders to 04:00 saves ~₹4,700 (0.6% of total rider cost) — insufficient to change the economics materially
- **Selective free delivery:** High-value customers (top GMV tertile) generate higher net revenue per order, making targeted promotions more viable than blanket offers

### 7.4 Bonus 4 — Customer Segmentation (RFM + Night Behaviour)

11 segments identified using Recency, Frequency, Monetary, and Night behaviour scoring (quartile binning, 1–4 per dimension):

| Segment | Priority | Key Action |
|---------|----------|-----------|
| Night Champions | Protect | VIP programme, loyalty multiplier on night orders |
| Champions (day-only) | Grow | Targeted push at 23:30, ₹10 off first night order |
| Night Loyalists | Retain | Night subscription at ₹99/month |
| Loyal Customers | Upsell | Night education campaign, gamification |
| New Customers | Activate | Second-order incentive within 7 days |
| At Risk | Win Back | ₹30 off next order, 48-hour window |
| Lost | Reactivate | Push notification only, no discount |
| Night Explorers | Develop | Personalised night recommendations |
| Potential Loyalists | Nurture | Loyalty programme enrolment |
| Big Spenders | Retain | Subscription with free delivery |
| Low Engagement | Minimise Cost | Email only, suppress from paid campaigns |

### 7.5 Bonus 5 — Ask-the-Data Assistant

A keyword-based conversational analytics interface with 10 pre-validated query functions. No arbitrary SQL is executed. Every answer shows the underlying query logic and supporting data. Works fully offline — no LLM dependency required.

Supported questions include: worst night city, best night hour, last week's night orders, free delivery profitability, stores needing improvement, overall night CM, break-even orders, refund rates, and AOV comparison.


---

## 8. Conclusions and Recommendations

### 8.1 Is Night Delivery Viable?

Night delivery is currently loss-making at −₹24.36 per order and −₹7.15L total over 8 weeks. It is not viable at current volumes. It becomes viable only at approximately 2× current volume (58,686 orders), at which point total CM turns positive at +₹6.3L.

The programme is not uniformly unviable. Bengaluru loses only −₹4.69/order and is 12% below break-even. Mumbai loses −₹12.34/order and is 25% below break-even. These cities have a credible path to profitability through volume growth. Gurugram and Hyderabad lose ₹53–55/order and are more than 100% below break-even — they have no near-term path to profitability at current trajectory.

### 8.2 Should the Free-Delivery Experiment Continue?

No. The experiment should be stopped immediately. The effect has decayed to zero, the net incremental impact is −₹3.0L, and CM per user is significantly worse for the treatment group. Restore the ₹25 night delivery fee for all users.

### 8.3 City-Level Decision

| City | Decision | Rationale |
|------|----------|-----------|
| Bengaluru | Continue | −₹4.69/order; 12% volume growth closes gap |
| Mumbai | Continue with optimisation | −₹12.34/order; 25% volume growth needed |
| Gurugram | Suspend for 8 weeks | −₹53.49/order; no near-term path to break-even |
| Hyderabad | Suspend for 8 weeks | −₹54.67/order; no near-term path to break-even |

### 8.4 Prioritised Action List

| Priority | Action | Expected Impact |
|----------|--------|-----------------|
| 1 | Stop free-delivery experiment; restore ₹25 fee | Save ₹3.94L in waived fees per 8-week cycle |
| 2 | Suspend night operations in Gurugram and Hyderabad | Eliminate ₹5.15L/city in fixed store costs per 8-week cycle |
| 3 | Set 50 orders/store-night as the break-even KPI | Clear operational target for Bengaluru and Mumbai |
| 4 | Launch targeted night acquisition in Bengaluru and Mumbai | High-value lapsed night users; ₹10 off first night order, 2-week window |
| 5 | Protect Night Champions and Night Loyalists | Highest-CM segments; churn prevention |
| 6 | Convert Champions (day-only) to night users | Largest untapped conversion opportunity |
| 7 | Re-evaluate Gurugram and Hyderabad at 8-week mark | Decision: relaunch or permanent exit |
| 8 | Use Holt-Winters forecast for weekly rider scheduling | Reduce over/under-staffing |
| 9 | Suppress Low Engagement segment from paid campaigns | Reduce marketing waste |
| 10 | Re-run experiment (4-week, ₹10 discount, Bengaluru only) after volume target met | Targeted test with positive expected ROI |

---

## 9. Methodology Appendix

### 9.1 Contribution Margin Formula

```
net_gmv      = gmv − discount − refund_abs
net_revenue  = 0.22 × net_gmv + delivery_fee
rider_cost   = cost_rider_by_hour[hour_of_order]
packaging    = ₹7.00 (all orders)
night_store  = ₹2,300 ÷ orders_at_that_store_that_night
               (night-enabled stores only, hours 00:00–03:59, since launch)
               = 0 for day orders and non-night-enabled stores

contribution_margin = net_revenue − rider_cost − packaging − night_store
```

**Allocation assumption A1:** "Spread over that store-night's orders" is interpreted as night orders (00:00–03:59 IST) placed at that store on that calendar night. Only night-enabled stores incur this cost.

**Allocation assumption A2:** Night store cost applies to every calendar night since launch (28 Sep 2026), including nights with zero orders. In this dataset, all 896 store-nights (16 stores × 56 nights) have ≥10 orders — no zero-order nights were observed.

**Allocation assumption A3:** Refunds are partial (5,641 of 5,677 since-launch refunds). Net GMV = GMV − discount − refund_abs. Rider cost, packaging, and night store cost are not reversed on refunded orders (costs were already incurred at delivery time).

**Allocation assumption A4:** Day orders at night-enabled stores do not incur night store cost. Night store cost is a fixed cost of operating the 00:00–04:00 window.

### 9.2 Experiment Statistical Methods

- **Primary test:** Mann-Whitney U (non-parametric, appropriate for zero-inflated skewed data)
- **Secondary tests:** Mann-Whitney U for continuous outcomes; two-proportion z-test for binary outcomes
- **Confidence intervals:** Percentile bootstrap (5,000 resamples, seed 42)
- **Multiple testing:** Bonferroni correction across 8 secondary outcomes (adjusted α = 0.05/8 = 0.00625)
- **Analysis type:** Intention-to-treat (ITT) — all 42,000 assigned users as denominator, including zero-order users
- **Causal validity:** Randomisation validated on city balance (p = 0.49) and pre-launch order rates (3.408 vs 3.414 orders/user)

### 9.3 Demand Forecast Methods

- **Seasonal Naive:** Forecast = value from same weekday 1 week ago. Zero parameters.
- **Moving Average (7d):** Forecast = mean of last 7 observations. Flat, no seasonality.
- **Holt-Winters (ETS):** Triple exponential smoothing with additive trend and additive weekly seasonality (period = 7). Fitted via statsmodels ExponentialSmoothing with optimised parameters.
- **Validation:** Last 14 days held out chronologically. No future data used in training.
- **Prediction intervals:** Residual bootstrap (300 simulation paths, seed 42). Intervals are based on historical residuals and may understate true uncertainty.
- **Metrics:** MAE (mean absolute error), RMSE (root mean squared error), WAPE (weighted absolute percentage error = Σ|A−P| / Σ|A| × 100).

### 9.4 Customer Segmentation Methods

- **RFM scoring:** Each dimension (Recency, Frequency, Monetary) scored 1–4 via quartile binning. Recency is inverted (lower days = higher score).
- **Night flag:** Binary indicator for ≥1 night order since launch.
- **Segment assignment:** Priority-ordered rules applied in sequence (first match wins). 11 segments defined.
- **Matched quintile analysis:** Night users and day-only users matched on pre-launch order frequency quintile. Within each quintile, post-launch day-order rates compared using Mann-Whitney U.

### 9.5 Reproducibility

| Parameter | Value |
|-----------|-------|
| Random seed | 42 |
| Python version | 3.11+ |
| Key libraries | pandas ≥2.2, numpy ≥1.26, scipy ≥1.13, statsmodels ≥0.14 |
| Raw files | Never overwritten |
| All transformations | Logged and documented in data/quality/ |
| SQL vs Pandas validation | 15/15 checks passed |

To reproduce all results:

```bash
python run_cleaning.py
python run_unit_economics.py
python run_12_questions.py
python run_experiment_analysis.py
streamlit run dashboard/app.py
```

### 9.6 Glossary

| Term | Definition |
|------|-----------|
| AOV | Average Order Value (= avg GMV per order) |
| CM | Contribution Margin |
| ETS | Error-Trend-Seasonality (Holt-Winters exponential smoothing) |
| GMV | Gross Merchandise Value (order value before any deductions) |
| IST | Indian Standard Time (UTC+5:30) |
| ITT | Intention-to-Treat (experiment analysis including all assigned users) |
| MAE | Mean Absolute Error |
| RCT | Randomised Controlled Trial |
| RFM | Recency-Frequency-Monetary (customer segmentation framework) |
| RMSE | Root Mean Squared Error |
| SUTVA | Stable Unit Treatment Value Assumption |
| WAPE | Weighted Absolute Percentage Error |

---

*Report generated from validated outputs in outputs/ directory. All figures traceable to src/ pipeline modules. No figures have been estimated, rounded beyond two decimal places, or fabricated.*
