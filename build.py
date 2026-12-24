import duckdb, re, glob, pandas as pd, os, json, shutil
os.makedirs('outputs', exist_ok=True)
if os.path.exists('outputs/zippto.duckdb'): os.remove('outputs/zippto.duckdb')
con = duckdb.connect('outputs/zippto.duckdb')
for f in ['sql/00_load.sql','sql/01_clean.sql']: con.execute(open(f).read())
con.execute(open('sql/04_experiment.sql').read())
parts = re.split(r'(?m)^-- @', open('sql/05_unit_economics.sql').read()); con.execute(parts[0])
def blocks(path):
    for blk in re.split(r'(?m)^-- @', open(path).read())[1:]:
        head, _, sql = blk.partition('\n'); tag, _, title = head.partition('|'); yield tag.strip(), title.strip(), sql.strip().rstrip(';')

ans = {}
for tag, title, sql in blocks('sql/03_answers.sql'): ans[tag] = (title, sql, con.sql(sql).df())
def n(x, d=0): return f"{x:,.{d}f}"
A = ans
night = A['Q6'][2].set_index('period'); share = A['Q3'][2].iloc[0]
rows = [
 ('Q1','How many delivered orders after cleaning (all 16 weeks)?', n(A['Q1'][2].iloc[0,0])),
 ('Q2','Net GMV by city since launch, ranked', '; '.join(f"{int(r['rank'])}. {r.city} INR {n(r.net_gmv)}" for _,r in A['Q2'][2].iterrows())),
 ('Q3','Share of orders since launch that are night orders', f"{share.night_share_pct:.2f}% ({n(share.night_orders)} of {n(share.orders_since_launch)})"),
 ('Q4','AOV night vs day since launch', '; '.join(f"{r.period}: INR {r.aov:.2f}" for _,r in A['Q4'][2].iterrows())),
 ('Q5','On-time % night vs day since launch', '; '.join(f"{r.period}: {r.on_time_pct:.2f}%" for _,r in A['Q5'][2].iterrows())),
 ('Q6','Contribution margin per order, night vs day', '; '.join(f"{p}: INR {night.loc[p,'contribution_margin_per_order']:.2f}" for p in ['night','day'])),
 ('Q7','City with the most negative CM per night order', f"{A['Q7'][2].iloc[0].city} (INR {A['Q7'][2].iloc[0].cm_per_night_order:.2f}); next: {A['Q7'][2].iloc[1].city} (INR {A['Q7'][2].iloc[1].cm_per_night_order:.2f})"),
 ('Q8','Night repeat rate (2+ night orders)', f"{A['Q8'][2].iloc[0].night_repeat_rate_pct:.2f}% ({n(A['Q8'][2].iloc[0].repeat_customers)} of {n(A['Q8'][2].iloc[0].night_customers)})"),
 ('Q9','Refund rate (refunded GMV / GMV) night vs day', '; '.join(f"{r.period}: {r.refund_rate_pct:.3f}%" for _,r in A['Q9'][2].iterrows())),
 ('Q10','Duplicate order rows removed', f"{n(A['Q10'][2].iloc[0,0])} (3,579 order rows + 123 refund rows)"),
 ('Q11','Raw rows with UTC timestamps', n(A['Q11'][2].iloc[0,0])),
 ('Q12','Night orders per assigned user: free vs control, % lift', '; '.join(f"{r.experiment_group}: {r.night_orders_per_user:.4f}" for _,r in A['Q12'][2].iterrows()) + f"; lift {A['Q12'][2].iloc[1].pct_lift_vs_control:+.2f}%"),
]
pd.DataFrame([dict(q=q, question=t, answer=a, query=A[q][1]) for q,t,a in rows]).to_csv('outputs/answer_table.csv', index=False)
for q in A: A[q][2].to_csv(f'outputs/{q}_result.csv', index=False)

for tag, title, sql in blocks('sql/02_data_quality.sql'): con.sql(sql).df().to_csv(f'outputs/{tag}.csv', index=False)
for tag, title, sql in blocks('sql/05_unit_economics.sql'): con.sql(sql).df().to_csv(f'outputs/{tag}.csv', index=False)

con.execute("""
CREATE OR REPLACE TABLE dash AS
WITH pool AS (SELECT city, CAST(date_diff('day', DATE '2026-08-03', night_date) // 7 AS INT)+1 AS week_no, sum(store_night_cost) AS pool FROM store_nights GROUP BY 1,2),
cnt AS (SELECT city, week_no, count(*) AS n FROM fact_orders WHERE is_night GROUP BY 1,2)
SELECT f.customer_id, f.city, f.store_id, f.order_date, f.week_no, f.hr, f.hour_band, f.is_night, f.since_launch,
  f.gmv, f.discount, f.delivery_fee, f.net_revenue, f.rider_cost, f.packaging_cost, f.variable_cm,
  CASE WHEN f.is_night THEN p.pool / c.n ELSE 0 END AS night_store_cost,
  f.refund_gmv, f.on_time, coalesce(f.experiment_group,'n/a') AS experiment_group
FROM fact_orders f LEFT JOIN pool p ON p.city=f.city AND p.week_no=f.week_no LEFT JOIN cnt c ON c.city=f.city AND c.week_no=f.week_no""")
con.execute("COPY dash TO 'app/dashboard_data.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY (select customer_id, city, experiment_group from exp_users) TO 'app/exp_users.parquet' (FORMAT parquet, COMPRESSION zstd)")
chk = con.execute("select sum(night_store_cost) from dash where since_launch").fetchone()[0]; print('allocated night store cost (should be 2,060,800):', chk)
shutil.copy('outputs/answer_table.csv', 'app/answers.csv')
print(pd.read_csv('outputs/answer_table.csv')[['q','answer']].to_string(index=False))
print('parquet MB', os.path.getsize('app/dashboard_data.parquet')/1e6)
