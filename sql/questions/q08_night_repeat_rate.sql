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
