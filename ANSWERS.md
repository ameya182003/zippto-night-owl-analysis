# The 12 answers (M3)

Night = 00:00-03:59 IST. Since launch = on/after 2026-09-28 00:00 IST. Clean, delivered, non-test, de-duplicated orders. Queries are in `sql/03_answers.sql` and re-checked in `tests/verify_pandas.py`.

| # | Question | Answer |
|---|---|---|
| 1 | How many delivered orders after cleaning (all 16 weeks)? | **316,981** |
| 2 | Net GMV by city since launch, ranked | **1. Bengaluru INR 32,123,772; 2. Mumbai INR 29,164,027; 3. Gurugram INR 17,017,373; 4. Hyderabad INR 16,815,853** |
| 3 | Share of orders since launch that are night orders | **16.89% (29,343 of 173,726)** |
| 4 | AOV night vs day since launch | **night: INR 475.08; day: INR 575.30** |
| 5 | On-time % night vs day since launch | **night: 80.31%; day: 66.58%** |
| 6 | Contribution margin per order, night vs day | **night: INR -21.52; day: INR 97.17** |
| 7 | City with the most negative CM per night order | **Hyderabad (INR -52.14); next: Gurugram (INR -50.65)** |
| 8 | Night repeat rate (2+ night orders) | **85.72% (7,687 of 8,968)** |
| 9 | Refund rate (refunded GMV / GMV) night vs day | **night: 2.719%; day: 1.810%** |
| 10 | Duplicate order rows removed | **3,702 (3,579 order rows + 123 refund rows)** |
| 11 | Raw rows with UTC timestamps | **102,224** |
| 12 | Night orders per assigned user: free vs control, % lift | **control: 0.6501; free_delivery: 0.7467; lift +14.85%** |

## Queries

### Q1. How many delivered orders after cleaning (all 16 weeks)?
```sql
SELECT count(*) AS delivered_orders_clean FROM fact_orders
```

### Q2. Net GMV by city since launch, ranked
```sql
SELECT rank() OVER (ORDER BY sum(gmv - refund_gmv) DESC) AS rank, city,
       round(sum(gmv),2) AS gmv, round(sum(refund_gmv),2) AS refunds, round(sum(gmv - refund_gmv),2) AS net_gmv
FROM fact_orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC
```

### Q3. Share of orders since launch that are night orders
```sql
SELECT round(100.0 * count(*) FILTER (WHERE is_night) / count(*), 2) AS night_share_pct,
       count(*) FILTER (WHERE is_night) AS night_orders, count(*) AS orders_since_launch
FROM fact_orders WHERE since_launch
```

### Q4. AOV night vs day since launch
```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, count(*) AS orders, round(avg(gmv),2) AS aov
FROM fact_orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC
```

### Q5. On-time % night vs day since launch
```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, count(*) AS orders,
       round(100.0 * avg(on_time::INT), 2) AS on_time_pct
FROM fact_orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC
```

### Q6. Contribution margin per order, night vs day
```sql
WITH pool AS (SELECT sum(store_night_cost) AS night_store_cost FROM store_nights),
agg AS (SELECT is_night, count(*) AS orders, sum(net_revenue) AS net_rev, sum(rider_cost) AS rider,
               sum(packaging_cost) AS pack, sum(variable_cm) AS var_cm
        FROM fact_orders WHERE since_launch GROUP BY is_night)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, orders,
       round(net_rev/orders,2) AS net_rev_per_order, round(rider/orders,2) AS rider_per_order,
       round(pack/orders,2) AS packaging_per_order,
       round(CASE WHEN is_night THEN night_store_cost ELSE 0 END / orders,2) AS night_store_per_order,
       round((var_cm - CASE WHEN is_night THEN night_store_cost ELSE 0 END)/orders,2) AS contribution_margin_per_order
FROM agg, pool ORDER BY is_night DESC
```

### Q7. City with the most negative CM per night order
```sql
WITH pool AS (SELECT city, sum(store_night_cost) AS c FROM store_nights GROUP BY 1)
SELECT f.city, count(*) AS night_orders, round(sum(f.variable_cm)/count(*),2) AS variable_cm_per_order,
       round(p.c/count(*),2) AS store_cost_per_order, round((sum(f.variable_cm)-p.c)/count(*),2) AS cm_per_night_order
FROM fact_orders f JOIN pool p USING (city) WHERE f.since_launch AND f.is_night
GROUP BY f.city, p.c ORDER BY cm_per_night_order ASC
```

### Q8. Night repeat rate (2+ night orders)
```sql
WITH c AS (SELECT customer_id, count(*) AS n FROM fact_orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS night_repeat_rate_pct FROM c
```

### Q9. Refund rate (refunded GMV / GMV) night vs day
```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(sum(gmv),2) AS gmv, round(sum(refund_gmv),2) AS refunded_gmv,
       round(100.0 * sum(refund_gmv) / sum(gmv), 3) AS refund_rate_pct
FROM fact_orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC
```

### Q10. Duplicate order rows removed
```sql
SELECT (SELECT count(*) FROM stg_orders) - (SELECT count(*) FROM orders_dedup) AS duplicate_rows_removed
```

### Q11. Raw rows with UTC timestamps
```sql
SELECT count(*) AS raw_rows_utc FROM raw_orders WHERE created_at LIKE '%Z'
```

### Q12. Night orders per assigned user: free vs control, % lift
```sql
WITH g AS (SELECT experiment_group, count(*) AS users FROM experiment GROUP BY 1),
o AS (SELECT experiment_group, count(*) AS night_orders FROM fact_orders WHERE since_launch AND is_night AND experiment_group IS NOT NULL GROUP BY 1)
SELECT g.experiment_group, g.users, o.night_orders, round(o.night_orders::DOUBLE / g.users, 5) AS night_orders_per_user,
       round(100 * (o.night_orders::DOUBLE / g.users) / (SELECT o2.night_orders::DOUBLE / g2.users FROM o o2 JOIN g g2 USING (experiment_group) WHERE experiment_group='control') - 100, 2) AS pct_lift_vs_control
FROM g JOIN o USING (experiment_group) ORDER BY experiment_group
```
