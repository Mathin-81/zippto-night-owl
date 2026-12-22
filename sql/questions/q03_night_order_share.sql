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
