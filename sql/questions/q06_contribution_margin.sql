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
