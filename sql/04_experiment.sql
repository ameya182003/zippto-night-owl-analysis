-- 04_experiment.sql : one row per assigned user (42,000). Unit of analysis = assigned customer (intention-to-treat).
CREATE OR REPLACE TABLE exp_users AS
WITH pre AS (   -- pre-experiment behaviour (3 Aug - 27 Sep): only day orders exist
  SELECT customer_id, count(*) AS pre_orders, sum(gmv) AS pre_gmv FROM fact_orders WHERE NOT since_launch GROUP BY 1),
post AS (
  SELECT customer_id,
    count(*) FILTER (WHERE is_night)                              AS night_orders,
    coalesce(sum(gmv) FILTER (WHERE is_night),0)                  AS night_gmv,
    coalesce(sum(variable_cm) FILTER (WHERE is_night),0)          AS night_var_cm,
    coalesce(sum(delivery_fee) FILTER (WHERE is_night),0)         AS night_fees,
    count(*) FILTER (WHERE NOT is_night)                          AS day_orders,
    coalesce(sum(gmv) FILTER (WHERE NOT is_night),0)              AS day_gmv,
    coalesce(sum(variable_cm) FILTER (WHERE NOT is_night),0)      AS day_var_cm
  FROM fact_orders WHERE since_launch GROUP BY 1)
SELECT e.customer_id, e.experiment_group, c.city, c.signup_date,
       date_diff('day', c.signup_date, DATE '2026-09-28') AS tenure_days,
       coalesce(pre.pre_orders,0) AS pre_orders, coalesce(pre.pre_gmv,0) AS pre_gmv,
       coalesce(post.night_orders,0) AS night_orders, coalesce(post.night_gmv,0) AS night_gmv,
       coalesce(post.night_var_cm,0) AS night_var_cm, coalesce(post.night_fees,0) AS night_fees,
       coalesce(post.day_orders,0) AS day_orders, coalesce(post.day_gmv,0) AS day_gmv, coalesce(post.day_var_cm,0) AS day_var_cm
FROM experiment e JOIN customers c USING (customer_id)
LEFT JOIN pre USING (customer_id) LEFT JOIN post USING (customer_id);

-- weekly user x week night orders (weeks since launch 1..8) for the novelty check
CREATE OR REPLACE TABLE exp_weekly AS
WITH wk AS (SELECT range+1 AS wk FROM range(8)),
u AS (SELECT customer_id, experiment_group FROM experiment),
n AS (SELECT customer_id, CAST(date_diff('day', DATE '2026-09-28', order_date) // 7 AS INT)+1 AS wk, count(*) AS night_orders,
             sum(variable_cm) AS night_var_cm, sum(gmv) AS night_gmv
      FROM fact_orders WHERE since_launch AND is_night GROUP BY 1,2)
SELECT u.customer_id, u.experiment_group, wk.wk, coalesce(n.night_orders,0) AS night_orders,
       coalesce(n.night_var_cm,0) AS night_var_cm, coalesce(n.night_gmv,0) AS night_gmv
FROM u CROSS JOIN wk LEFT JOIN n ON n.customer_id=u.customer_id AND n.wk=wk.wk;
