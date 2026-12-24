-- 01_clean.sql : staging -> cleaned fact tables
-- Issues handled (counts are reproduced in 02_data_quality.sql):
--  1. Duplicate order rows (same order_id repeated in one system or across both)
--  2. 13 city spellings -> 4 canonical cities (derived from store_id, the authoritative key)
--  3. Mixed timezones: legacy_pos stamps are UTC ('...Z'), app stamps are IST -> convert all to IST
--  4. Refunds stored as separate negative rows (order_id suffix '-R')
--  5. Test orders (is_test = true / customer C_TEST_QA)
--  6. Cancelled orders (not delivered -> out of scope)

CREATE OR REPLACE TABLE stg_orders AS
SELECT
  o.order_id,
  regexp_replace(o.order_id, '-R$', '')                         AS base_order_id,
  o.order_id LIKE '%-R'                                        AS is_refund_row,
  o.customer_id, o.store_id, o.rider_id,
  o.city                                                       AS city_raw,
  s.city                                                       AS city,           -- canonical
  s.night_enabled,
  o.created_at                                                 AS created_at_raw,
  o.source_system,
  o.created_at LIKE '%Z'                                       AS ts_is_utc,
  CASE WHEN o.created_at LIKE '%Z'
       THEN strptime(replace(replace(o.created_at,'T',' '),'Z',''), '%Y-%m-%d %H:%M:%S') + INTERVAL 330 MINUTE
       ELSE strptime(o.created_at, '%Y-%m-%d %H:%M:%S') END    AS ts_ist,
  -- what a naive analyst would get by ignoring the UTC stamps:
  strptime(replace(replace(o.created_at,'T',' '),'Z',''), '%Y-%m-%d %H:%M:%S') AS ts_naive,
  o.status,
  o.gmv::DOUBLE AS gmv, o.discount::DOUBLE AS discount, o.delivery_fee::DOUBLE AS delivery_fee,
  o.promo_code, o.promised_minutes::INT AS promised_minutes, o.delivered_minutes::DOUBLE AS delivered_minutes,
  o.is_test = 'True' AS is_test
FROM raw_orders o JOIN stores s USING (store_id);

-- Dedupe on order_id. Duplicates are identical in every business field once timestamps are in IST,
-- so we keep one row per order_id, preferring the 'app' row (already IST, no conversion needed).
CREATE OR REPLACE TABLE orders_dedup AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY (source_system='app') DESC, created_at_raw) AS rn
  FROM stg_orders) WHERE rn = 1;

-- Hour band used throughout (IST). Night = 00:00-03:59 as defined in the brief.
CREATE OR REPLACE MACRO hour_band(h) AS
  CASE WHEN h < 4 THEN '1 Night (00-04)'
       WHEN h < 12 THEN '2 Morning (06-12)'
       WHEN h < 17 THEN '3 Afternoon (12-17)'
       WHEN h < 22 THEN '4 Evening (17-22)'
       ELSE '5 Late evening (22-24)' END;

-- FACT: clean, delivered, non-test orders with cost build-up
CREATE OR REPLACE TABLE fact_orders AS
SELECT
  d.order_id, d.customer_id, d.store_id, d.city, d.night_enabled,
  d.ts_ist, CAST(d.ts_ist AS DATE) AS order_date, hour(d.ts_ist) AS hr,
  hour_band(hour(d.ts_ist)) AS hour_band,
  hour(d.ts_ist) < 4 AS is_night,
  d.ts_ist >= p.launch_ts_ist AS since_launch,
  CAST(date_diff('day', DATE '2026-08-03', CAST(d.ts_ist AS DATE)) // 7 AS INT) + 1 AS week_no,
  d.gmv, d.discount, d.delivery_fee, d.promo_code,
  d.promised_minutes, d.delivered_minutes, d.delivered_minutes <= d.promised_minutes AS on_time,
  p.gross_margin_on_goods * (d.gmv - d.discount) + d.delivery_fee AS net_revenue,
  rc.rider_cost_per_order AS rider_cost,
  p.packaging_cost_per_order AS packaging_cost,
  p.gross_margin_on_goods * (d.gmv - d.discount) + d.delivery_fee - rc.rider_cost_per_order - p.packaging_cost_per_order AS variable_cm,
  COALESCE(r.refund_gmv, 0) AS refund_gmv,
  e.experiment_group
FROM orders_dedup d
CROSS JOIN params p
JOIN rider_cost rc ON rc.hour = hour(d.ts_ist)
LEFT JOIN (SELECT base_order_id, sum(-gmv) AS refund_gmv FROM orders_dedup WHERE is_refund_row AND NOT is_test GROUP BY 1) r
       ON r.base_order_id = d.order_id
LEFT JOIN experiment e USING (customer_id)
WHERE NOT d.is_refund_row AND d.status = 'DELIVERED' AND NOT d.is_test;

-- Night store cost pool: every night-enabled store x every night since launch (incl. nights with zero orders)
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(dt AS DATE) AS night_date, p.night_store_cost_per_store_per_night AS store_night_cost
FROM stores s CROSS JOIN params p
CROSS JOIN generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) t(dt)
WHERE s.night_enabled;
