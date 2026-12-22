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
