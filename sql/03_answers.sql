-- 03_answers.sql : the 12 business questions. Night = 00:00-03:59 IST. Since launch = ts_ist >= 2026-09-28 00:00 IST.
-- All on fact_orders (deduped, test-free, delivered, IST) built in 01_clean.sql.

-- @Q1 | Delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS delivered_orders_clean FROM fact_orders;

-- @Q2 | Net GMV (GMV - refunds) by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(gmv - refund_gmv) DESC) AS rank, city,
       round(sum(gmv),2) AS gmv, round(sum(refund_gmv),2) AS refunds, round(sum(gmv - refund_gmv),2) AS net_gmv
FROM fact_orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- @Q3 | Share of orders since launch that are night orders (%)
SELECT round(100.0 * count(*) FILTER (WHERE is_night) / count(*), 2) AS night_share_pct,
       count(*) FILTER (WHERE is_night) AS night_orders, count(*) AS orders_since_launch
FROM fact_orders WHERE since_launch;

-- @Q4 | Average order value (GMV), night vs day, since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, count(*) AS orders, round(avg(gmv),2) AS aov
FROM fact_orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- @Q5 | On-time % (delivered_minutes <= promised_minutes), night vs day, since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, count(*) AS orders,
       round(100.0 * avg(on_time::INT), 2) AS on_time_pct
FROM fact_orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- @Q6 | Contribution margin per order, night vs day, since launch.
--      net revenue = 22%*(GMV - discount) + delivery fee; less rider (by hour), packaging 7, and night store cost
--      (2,300 x 16 night-enabled stores x 56 nights = 2,060,800, incl. store-nights with no orders)
WITH pool AS (SELECT sum(store_night_cost) AS night_store_cost FROM store_nights),
agg AS (SELECT is_night, count(*) AS orders, sum(net_revenue) AS net_rev, sum(rider_cost) AS rider,
               sum(packaging_cost) AS pack, sum(variable_cm) AS var_cm
        FROM fact_orders WHERE since_launch GROUP BY is_night)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, orders,
       round(net_rev/orders,2) AS net_rev_per_order, round(rider/orders,2) AS rider_per_order,
       round(pack/orders,2) AS packaging_per_order,
       round(CASE WHEN is_night THEN night_store_cost ELSE 0 END / orders,2) AS night_store_per_order,
       round((var_cm - CASE WHEN is_night THEN night_store_cost ELSE 0 END)/orders,2) AS contribution_margin_per_order
FROM agg, pool ORDER BY is_night DESC;

-- @Q7 | City with the most negative contribution margin per night order
WITH pool AS (SELECT city, sum(store_night_cost) AS c FROM store_nights GROUP BY 1)
SELECT f.city, count(*) AS night_orders, round(sum(f.variable_cm)/count(*),2) AS variable_cm_per_order,
       round(p.c/count(*),2) AS store_cost_per_order, round((sum(f.variable_cm)-p.c)/count(*),2) AS cm_per_night_order
FROM fact_orders f JOIN pool p USING (city) WHERE f.since_launch AND f.is_night
GROUP BY f.city, p.c ORDER BY cm_per_night_order ASC;

-- @Q8 | Night repeat rate: of customers with a night order since launch, % with 2+ night orders
WITH c AS (SELECT customer_id, count(*) AS n FROM fact_orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS night_repeat_rate_pct FROM c;

-- @Q9 | Refund rate (refunded GMV / GMV), night vs day, since launch (refund attributed to the original order's period)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(sum(gmv),2) AS gmv, round(sum(refund_gmv),2) AS refunded_gmv,
       round(100.0 * sum(refund_gmv) / sum(gmv), 3) AS refund_rate_pct
FROM fact_orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- @Q10 | Duplicate order rows removed
SELECT (SELECT count(*) FROM stg_orders) - (SELECT count(*) FROM orders_dedup) AS duplicate_rows_removed;

-- @Q11 | Raw rows with UTC timestamps
SELECT count(*) AS raw_rows_utc FROM raw_orders WHERE created_at LIKE '%Z';

-- @Q12 | Experiment: night orders per assigned user since launch, free_delivery vs control, % lift
WITH g AS (SELECT experiment_group, count(*) AS users FROM experiment GROUP BY 1),
o AS (SELECT experiment_group, count(*) AS night_orders FROM fact_orders WHERE since_launch AND is_night AND experiment_group IS NOT NULL GROUP BY 1)
SELECT g.experiment_group, g.users, o.night_orders, round(o.night_orders::DOUBLE / g.users, 5) AS night_orders_per_user,
       round(100 * (o.night_orders::DOUBLE / g.users) / (SELECT o2.night_orders::DOUBLE / g2.users FROM o o2 JOIN g g2 USING (experiment_group) WHERE experiment_group='control') - 100, 2) AS pct_lift_vs_control
FROM g JOIN o USING (experiment_group) ORDER BY experiment_group;
