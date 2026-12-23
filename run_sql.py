import duckdb, sys, glob
con = duckdb.connect('outputs/zippto.duckdb')
for f in sorted(glob.glob('sql/0[01]_*.sql')):
    con.execute(open(f).read()); print('ran', f)
print(con.sql("select count(*) fact, min(ts_ist), max(ts_ist) from fact_orders").fetchall())
print(con.sql("select count(*) from store_nights").fetchall())
