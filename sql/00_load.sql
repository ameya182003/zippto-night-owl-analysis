-- 00_load.sql : register raw files as tables (DuckDB)
CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv('data/orders.csv', all_varchar=true);
CREATE OR REPLACE TABLE stores     AS SELECT * FROM read_csv('data/stores.csv');
CREATE OR REPLACE TABLE customers  AS SELECT * FROM read_csv('data/customers.csv');
CREATE OR REPLACE TABLE riders     AS SELECT * FROM read_csv('data/riders.csv');
CREATE OR REPLACE TABLE experiment AS SELECT * FROM read_csv('data/experiment_assignment.csv');
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv');
-- Parameters from cost_sheet.json (hard-coded here, source: data/cost_sheet.json)
CREATE OR REPLACE TABLE params AS SELECT
  0.22  AS gross_margin_on_goods,
  7.0   AS packaging_cost_per_order,
  2300.0 AS night_store_cost_per_store_per_night,
  TIMESTAMP '2026-09-28 00:00:00' AS launch_ts_ist;
