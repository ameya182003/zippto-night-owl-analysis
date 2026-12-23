import duckdb, numpy as np, pandas as pd, json
from scipy import stats
con = duckdb.connect('outputs/zippto.duckdb', read_only=True)
B = {}

d = con.sql("""
 WITH day AS (SELECT customer_id, count(*) FILTER (WHERE NOT since_launch) AS pre_day, count(*) FILTER (WHERE since_launch AND NOT is_night) AS post_day
              FROM fact_orders WHERE NOT is_night GROUP BY 1),
 nt AS (SELECT customer_id, count(*) AS n FROM fact_orders WHERE since_launch AND is_night GROUP BY 1)
 SELECT e.customer_id, e.experiment_group, coalesce(day.pre_day,0) pre_day, coalesce(day.post_day,0) post_day, coalesce(nt.n,0) night_n
 FROM experiment e LEFT JOIN day USING(customer_id) LEFT JOIN nt USING(customer_id)""").df()
d['night_user'] = d.night_n > 0; d['delta'] = d.post_day - d.pre_day
g = d.groupby('night_user').agg(users=('customer_id','count'), pre_day=('pre_day','mean'), post_day=('post_day','mean'), delta=('delta','mean'))
g['pct_change'] = g.post_day/g.pre_day-1
a, b = d[d.night_user].delta, d[~d.night_user].delta
did = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
B['day_behaviour'] = dict(table=g.reset_index().to_dict('records'), did=did, lo=did-1.96*se, hi=did+1.96*se, p=2*(1-stats.norm.cdf(abs(did/se))))
print(g.round(3)); print('DiD:', round(did,3), (round(did-1.96*se,3), round(did+1.96*se,3)))

s = con.sql("SELECT order_date, city, count(*) n FROM fact_orders WHERE since_launch AND is_night GROUP BY 1,2").df()
s['order_date'] = pd.to_datetime(s.order_date); s['dow'] = s.order_date.dt.dayofweek
s['week'] = ((s.order_date - pd.Timestamp('2026-09-28')).dt.days//7)+1
def fcst(train, dates):
    rows = []
    for city, g in train.groupby('city'):
        lvl = g.groupby('dow').n.mean()
        rows += [dict(city=city, order_date=dt, forecast=lvl[dt.dayofweek]) for dt in dates]
    return pd.DataFrame(rows)

fc = fcst(s[(s.week>=3)&(s.week<=6)], pd.date_range('2026-11-09','2026-11-22')).merge(s[s.week>=7][['order_date','city','n']], on=['order_date','city'])
wkm = fc.assign(w=(fc.order_date-pd.Timestamp('2026-11-09')).dt.days//7).groupby(['city','w'])[['forecast','n']].sum()
tot_m = fc.assign(w=(fc.order_date-pd.Timestamp('2026-11-09')).dt.days//7).groupby('w')[['forecast','n']].sum()
B['backtest'] = dict(city_weekly_mape_pct=float((np.abs(wkm.forecast-wkm.n)/wkm.n).mean()*100),
                     total_weekly_mape_pct=float((np.abs(tot_m.forecast-tot_m.n)/tot_m.n).mean()*100),
                     city_daily_mape_pct=float((np.abs(fc.forecast-fc.n)/fc.n).mean()*100))
F = fcst(s[s.week>=5], pd.date_range('2026-11-23','2026-12-20'))
F['week'] = ((F.order_date-pd.Timestamp('2026-11-23')).dt.days//7)+1
wk = F.groupby('week').forecast.sum().reset_index()
err = B['backtest']['city_weekly_mape_pct']/100*1.25
wk['lo80'] = wk.forecast*(1-1.28*err); wk['hi80'] = wk.forecast*(1+1.28*err)
wk['week_start'] = (pd.Timestamp('2026-11-23')+pd.to_timedelta((wk.week-1)*7, unit='D')).dt.strftime('%Y-%m-%d')
F['order_date'] = F.order_date.dt.strftime('%Y-%m-%d')
F.to_csv('outputs/forecast_daily_by_city.csv', index=False); wk.to_csv('outputs/forecast_weekly_total.csv', index=False)
cw = F.groupby('city').forecast.sum().round(0).to_dict()
B['forecast'] = dict(total_4wk=float(F.forecast.sum()), by_city_4wk=cw, weekly=wk.round(0).to_dict('records'),
                     last4wk_actual=int(s[s.week>=5].n.sum()), caveat='assumes the weeks 5-8 plateau continues; no festive-season uplift is modelled (only 8 weeks of night history)')
B['dow_profile_weeks5_8'] = s[s.week>=5].groupby('dow').n.mean().round(1).to_dict()
print(B['backtest']); print(wk.round(0).to_string()); print(cw, B['forecast']['last4wk_actual'])
json.dump(B, open('outputs/bonus_results.json','w'), indent=1, default=float)
