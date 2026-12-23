import pandas as pd, numpy as np, json
o = pd.read_csv('data/orders.csv'); st = pd.read_csv('data/stores.csv'); ex = pd.read_csv('data/experiment_assignment.csv'); rc = pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
utc = o.created_at.str.endswith('Z'); t = pd.to_datetime(o.created_at.str.replace('T',' ').str.replace('Z',''))
o['ts'] = t + pd.to_timedelta(np.where(utc, 330, 0), unit='m')
o = o.merge(st[['store_id','city']].rename(columns={'city':'c2'}), on='store_id'); o['city'] = o.c2
print('raw', len(o), 'utc rows', utc.sum())
o = o.sort_values('source_system').drop_duplicates('order_id')
print('dups removed', 340249-len(o))
ref = o[o.order_id.str.endswith('-R')].copy(); ref['base'] = ref.order_id.str[:-2]
d = o[(~o.order_id.str.endswith('-R')) & (o.status=='DELIVERED') & (~o.is_test)].copy()
print('Q1', len(d))
d = d.merge(ref[['base','gmv']].rename(columns={'base':'order_id','gmv':'ref'}), on='order_id', how='left').fillna({'ref':0}); d['ref'] = -d.ref
d['h'] = d.ts.dt.hour; d['night'] = d.h < 4; s = d[d.ts >= '2026-09-28'].copy()
print('Q2', (s.gmv-s.ref).groupby(s.city).sum().sort_values(ascending=False).round(2).to_dict())
print('Q3', round(s.night.mean()*100,2), 'Q4', s.groupby('night').gmv.mean().round(2).to_dict())
print('Q5', (s.delivered_minutes<=s.promised_minutes).groupby(s.night).mean().mul(100).round(2).to_dict())
s['vcm'] = 0.22*(s.gmv-s.discount)+s.delivery_fee - s.h.map(rc) - 7
pool = 2300*16*56
print('Q6 night', round((s[s.night].vcm.sum()-pool)/s.night.sum(),2), 'day', round(s[~s.night].vcm.mean(),2))
nn = s[s.night].groupby('city').vcm.agg(['sum','count']); nn['cm'] = (nn['sum']-2300*4*56)/nn['count']; print('Q7', nn.cm.round(2).to_dict())
cnt = s[s.night].groupby('customer_id').size(); print('Q8', round((cnt>=2).mean()*100,2))
print('Q9', (s.groupby('night').ref.sum()/s.groupby('night').gmv.sum()*100).round(3).to_dict())
g = ex.set_index('customer_id').experiment_group; n = s[s.night].customer_id.map(g).value_counts(); sz = g.value_counts()
r = (n/sz); print('Q12', r.round(4).to_dict(), 'lift', round((r['free_delivery']/r['control']-1)*100,2))
