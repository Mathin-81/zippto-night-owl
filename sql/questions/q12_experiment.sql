-- Q12: Experiment — night orders per assigned user, free_delivery vs control, % lift
-- CRITICAL: denominator = ALL assigned users (42,000), not just users who placed orders
-- Night orders = is_night = TRUE AND is_since_launch = TRUE
-- Lift = (free_delivery_mean / control_mean - 1) * 100

WITH night_orders_per_user AS (
    SELECT
        o.customer_id,
        COUNT(*) AS night_orders
    FROM   orders_clean o
    WHERE  o.is_night        = TRUE
      AND  o.is_since_launch = TRUE
    GROUP  BY o.customer_id
),
all_assigned_users AS (
    -- All 42,000 assigned users, including those with zero night orders
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(n.night_orders, 0) AS night_orders
    FROM   experiment_assignment e
    LEFT   JOIN night_orders_per_user n ON e.customer_id = n.customer_id
),
group_stats AS (
    SELECT
        experiment_group,
        COUNT(*)                                    AS assigned_users,
        SUM(night_orders)                           AS total_night_orders,
        ROUND(AVG(night_orders), 4)                 AS avg_night_orders_per_user,
        ROUND(MEDIAN(night_orders), 4)              AS median_night_orders_per_user
    FROM   all_assigned_users
    GROUP  BY experiment_group
)
SELECT
    g.*,
    ROUND(
        (MAX(CASE WHEN experiment_group = 'free_delivery' THEN avg_night_orders_per_user END)
         OVER ()
         /
         MAX(CASE WHEN experiment_group = 'control' THEN avg_night_orders_per_user END)
         OVER ()
         - 1) * 100,
    2) AS pct_lift_vs_control
FROM   group_stats g
ORDER  BY experiment_group;
