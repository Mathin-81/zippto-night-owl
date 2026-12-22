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
