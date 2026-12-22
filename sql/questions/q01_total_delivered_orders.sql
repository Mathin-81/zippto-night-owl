-- Q1: Total delivered orders after cleaning (all 16 weeks)
-- Denominator: all cleaned delivered orders, no date filter
-- Definition: status = DELIVERED, is_test = FALSE, duplicates removed, city normalised

SELECT COUNT(*) AS total_delivered_orders
FROM   orders_clean;
