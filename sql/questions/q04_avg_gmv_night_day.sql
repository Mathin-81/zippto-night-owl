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
