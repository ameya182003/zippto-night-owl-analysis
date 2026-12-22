-- 05_unit_economics.sql (M2): margin build-up by hour band and city, since launch
-- Night store cost is a fixed pool (2,300 x night-enabled stores x 56 nights, incl. empty store-nights) spread over that city's night orders.
CREATE OR REPLACE TABLE city_night_pool AS
SELECT city, count(DISTINCT store_id) AS night_stores, count(DISTINCT night_date) AS nights, sum(store_night_cost) AS pool FROM store_nights GROUP BY 1;

CREATE OR REPLACE TABLE ue_band_city AS
SELECT f.hour_band, f.city, count(*) AS orders,
  sum(gmv) AS gmv, sum(discount) AS discount, sum(delivery_fee) AS delivery_fees,
  sum(net_revenue) AS net_revenue, sum(rider_cost) AS rider_cost, sum(packaging_cost) AS packaging_cost,
  sum(variable_cm) AS variable_cm,
  CASE WHEN bool_or(is_night) THEN max(p.pool) ELSE 0 END AS night_store_cost
FROM fact_orders f JOIN city_night_pool p USING (city)
WHERE since_launch GROUP BY f.hour_band, f.city;

-- Output: per-order margin build-up (the CFO table)
-- @UE1 | Margin build-up per order by hour band (all cities)
SELECT hour_band, sum(orders) AS orders,
  round(sum(gmv)/sum(orders),2) AS gmv, round(sum(discount)/sum(orders),2) AS discount, round(sum(delivery_fees)/sum(orders),2) AS delivery_fee,
  round(sum(net_revenue)/sum(orders),2) AS net_revenue, round(sum(rider_cost)/sum(orders),2) AS rider, round(sum(packaging_cost)/sum(orders),2) AS packaging,
  round(sum(night_store_cost)/sum(orders),2) AS night_store, round((sum(variable_cm)-sum(night_store_cost))/sum(orders),2) AS contribution_margin
FROM ue_band_city GROUP BY hour_band ORDER BY hour_band;

-- @UE2 | Contribution margin per order: hour band x city
SELECT hour_band, city, orders, round((variable_cm-night_store_cost)/orders,2) AS cm_per_order,
       round(variable_cm/orders,2) AS variable_cm_per_order, round(night_store_cost/orders,2) AS store_cost_per_order
FROM ue_band_city ORDER BY hour_band, city;

-- @UE3 | Night: total P&L since launch and break-even volume
WITH n AS (SELECT sum(orders) AS orders, sum(variable_cm) AS vcm, sum(night_store_cost) AS pool FROM ue_band_city WHERE hour_band LIKE '1 %')
SELECT orders AS night_orders, round(vcm,0) AS variable_cm_total, round(pool,0) AS store_cost_total, round(vcm-pool,0) AS night_contribution_total,
       round(vcm/orders,2) AS variable_cm_per_order, round(orders/896.0,2) AS orders_per_store_night,
       round(2300/(vcm/orders),1) AS breakeven_orders_per_store_night FROM n;

-- @UE4 | Night break-even by city
SELECT f.city, count(*) AS night_orders, round(count(*)/(max(p.night_stores)*max(p.nights)),1) AS orders_per_store_night,
       round(2300/(sum(variable_cm)/count(*)),1) AS breakeven_orders_per_store_night,
       round(sum(variable_cm)-max(p.pool),0) AS night_contribution_total
FROM fact_orders f JOIN city_night_pool p USING (city) WHERE since_launch AND is_night GROUP BY f.city ORDER BY night_contribution_total;

-- @UE5 | Night margin by hour (00-03) and by city: variable margin only (rider cost is flat 58 across 00-03)
SELECT hr, count(*) AS orders, round(avg(variable_cm),2) AS variable_cm_per_order, round(avg(on_time::INT)*100,1) AS on_time_pct
FROM fact_orders WHERE since_launch AND is_night GROUP BY hr ORDER BY hr;

-- @UE6 | Sensitivity: refunds. CM per order if refunded GMV is charged at 22% (margin lost) or 100% (cash back, goods unrecoverable)
WITH a AS (SELECT is_night, count(*) AS n, sum(variable_cm) AS v, sum(refund_gmv) AS r FROM fact_orders WHERE since_launch GROUP BY 1),
pool AS (SELECT sum(store_night_cost) AS c FROM store_nights)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  round((v - CASE WHEN is_night THEN c ELSE 0 END)/n,2) AS cm_headline,
  round((v - 0.22*r - CASE WHEN is_night THEN c ELSE 0 END)/n,2) AS cm_refund_at_22pct,
  round((v - r - CASE WHEN is_night THEN c ELSE 0 END)/n,2) AS cm_refund_at_100pct
FROM a, pool ORDER BY is_night DESC;
