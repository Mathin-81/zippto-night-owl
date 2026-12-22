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
