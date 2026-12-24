-- 02_data_quality.sql : every issue, rows affected, before/after (M1)
-- @DQ01 | Raw rows loaded
SELECT count(*) AS raw_rows, count(DISTINCT order_id) AS distinct_order_ids FROM raw_orders;

-- @DQ02 | Duplicate order rows (same order_id twice; one app + one legacy_pos in 1,547 of 3,702 cases)
SELECT (SELECT count(*) FROM stg_orders) - (SELECT count(*) FROM orders_dedup) AS duplicate_rows_removed,
       (SELECT count(*) FROM stg_orders WHERE NOT is_refund_row) - (SELECT count(*) FROM orders_dedup WHERE NOT is_refund_row) AS of_which_order_rows,
       (SELECT count(*) FROM stg_orders WHERE is_refund_row) - (SELECT count(*) FROM orders_dedup WHERE is_refund_row) AS of_which_refund_rows,
       (SELECT count(*) FROM (SELECT order_id FROM stg_orders GROUP BY 1 HAVING count(DISTINCT source_system)=2)) AS dup_ids_spanning_both_systems,
       (SELECT count(*) FROM (SELECT order_id FROM stg_orders GROUP BY 1 HAVING count(*)>1 AND count(DISTINCT created_at_raw)=1)) AS dup_ids_byte_identical;

-- @DQ03 | City spellings -> canonical (from stores table)
SELECT city_raw, city AS city_clean, count(*) AS rows_affected
FROM stg_orders GROUP BY 1,2 ORDER BY 2,3 DESC;

-- @DQ04 | Rows whose city text needed fixing
SELECT count(*) FILTER (WHERE city_raw <> city) AS rows_with_non_canonical_city, count(*) AS total_rows,
       count(DISTINCT city_raw) AS spellings_before, count(DISTINCT city) AS cities_after FROM stg_orders;

-- @DQ05 | Timestamps in UTC (legacy_pos, 'Z' suffix) vs IST (app)
SELECT source_system, ts_is_utc, count(*) AS rows FROM stg_orders GROUP BY 1,2 ORDER BY 1;

-- @DQ06 | Why UTC matters: unique clean delivered orders put in the wrong day/night band if UTC stamps were read as IST
SELECT count(*) FILTER (WHERE (hour(ts_naive) < 4) <> (hour(ts_ist) < 4)) AS orders_misclassified_night_vs_day,
       count(*) FILTER (WHERE CAST(ts_naive AS DATE) <> CAST(ts_ist AS DATE)) AS orders_on_wrong_date,
       count(*) FILTER (WHERE (ts_naive >= TIMESTAMP '2026-09-28') <> (ts_ist >= TIMESTAMP '2026-09-28')) AS orders_wrong_side_of_launch
FROM orders_dedup WHERE NOT is_refund_row AND status='DELIVERED' AND NOT is_test AND ts_is_utc;

-- @DQ07 | Refunds as negative rows
SELECT count(*) AS refund_rows_raw, count(DISTINCT order_id) AS refund_rows_after_dedupe, sum(-gmv) FILTER (WHERE order_id IN (SELECT order_id FROM orders_dedup)) AS refunded_gmv_dedup
FROM stg_orders WHERE is_refund_row;

-- @DQ08 | Test orders
SELECT count(*) AS test_rows_raw, count(DISTINCT order_id) AS test_orders_after_dedupe,
       count(DISTINCT customer_id) AS test_customers, min(customer_id) AS test_customer_id,
       count(*) FILTER (WHERE customer_id <> 'C_TEST_QA') AS test_rows_not_from_test_customer
FROM stg_orders WHERE is_test;

-- @DQ09 | Status mix after dedupe (only DELIVERED are analysed; REFUNDED rows are negative adjustments)
SELECT status, is_refund_row, count(*) AS rows FROM orders_dedup GROUP BY 1,2 ORDER BY 1;

-- @DQ10 | Waterfall: raw rows -> clean delivered orders
SELECT
 (SELECT count(*) FROM stg_orders) AS raw_rows,
 (SELECT count(*) FROM orders_dedup) AS after_dedupe,
 (SELECT count(*) FROM orders_dedup WHERE NOT is_refund_row) AS minus_refund_rows,
 (SELECT count(*) FROM orders_dedup WHERE NOT is_refund_row AND status<>'CANCELLED') AS minus_cancelled,
 (SELECT count(*) FROM fact_orders) AS minus_test_equals_clean_delivered;

-- @DQ11 | Integrity checks that passed (no action needed)
SELECT
 (SELECT count(*) FROM raw_orders r LEFT JOIN stores s USING(store_id) WHERE s.store_id IS NULL) AS orders_with_unknown_store,
 (SELECT count(*) FROM fact_orders WHERE night_enabled = false AND is_night) AS night_orders_in_non_night_stores,
 (SELECT count(*) FROM fact_orders WHERE is_night AND NOT since_launch) AS night_orders_before_launch,
 (SELECT count(*) FROM fact_orders WHERE delivered_minutes IS NULL) AS delivered_without_minutes,
 (SELECT count(*) FROM fact_orders f JOIN customers c USING(customer_id) WHERE f.order_date < c.signup_date) AS orders_before_signup,
 (SELECT count(*) FROM fact_orders WHERE customer_id NOT IN (SELECT customer_id FROM experiment)) AS orders_by_customers_not_in_experiment;

-- @DQ12 | Cross-system duplicates before and after the shift
SELECT count(*) AS pairs,
  count(*) FILTER (WHERE a.ts_ist = l.ts_ist) AS match_after,
  count(*) FILTER (WHERE a.ts_naive = l.ts_naive) AS match_before
FROM stg_orders a JOIN stg_orders l USING (order_id)
WHERE a.source_system = 'app' AND l.source_system = 'legacy_pos';