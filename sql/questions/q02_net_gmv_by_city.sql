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
