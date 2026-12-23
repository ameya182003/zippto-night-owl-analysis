import duckdb, json, numpy as np, pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
rng = np.random.default_rng(42)
con = duckdb.connect('outputs/zippto.duckdb', read_only=True)
u = con.sql("select * from exp_users").df()
w = con.sql("select * from exp_weekly").df()
f, c = u[u.experiment_group=='free_delivery'], u[u.experiment_group=='control']
R = {}

def ratio_ci(a, b, z=1.96):

    ma, mb = a.mean(), b.mean()
    se_log = np.sqrt(a.var(ddof=1)/(len(a)*ma**2) + b.var(ddof=1)/(len(b)*mb**2))
    lr = np.log(ma/mb)
    return dict(lift=ma/mb-1, lo=np.exp(lr-z*se_log)-1, hi=np.exp(lr+z*se_log)-1)
def diff_ci(a, b):
    t = stats.ttest_ind(a, b, equal_var=False); d = a.mean()-b.mean()
    se = np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    return dict(diff=d, lo=d-1.96*se, hi=d+1.96*se, p=t.pvalue, mean_free=a.mean(), mean_control=b.mean())

n1, n0 = len(f), len(c)
R['srm'] = dict(n_free=n1, n_control=n0, chi2_p=stats.chisquare([n1, n0]).pvalue)
bal = {}
for col in ['pre_orders','pre_gmv','tenure_days']:
    r = diff_ci(f[col], c[col]); smd = (f[col].mean()-c[col].mean())/np.sqrt((f[col].var()+c[col].var())/2)
    bal[col] = dict(free=r['mean_free'], control=r['mean_control'], smd=smd, p=r['p'])
ct = pd.crosstab(u.city, u.experiment_group); bal['city_chi2_p'] = stats.chi2_contingency(ct)[1]
R['balance'] = bal

u['conv'] = (u.night_orders > 0).astype(int)
f, c = u[u.experiment_group=='free_delivery'], u[u.experiment_group=='control']
R['orders_per_user'] = {**diff_ci(f.night_orders, c.night_orders), **{'rel_'+k: v for k, v in ratio_ci(f.night_orders, c.night_orders).items()}}

obs = f.night_orders.mean()-c.night_orders.mean(); x = u.night_orders.values; lab = (u.experiment_group=='free_delivery').values
perm = np.empty(5000)
for i in range(5000):
    p = rng.permutation(lab); perm[i] = x[p].mean()-x[~p].mean()
R['orders_per_user']['perm_p'] = float((np.abs(perm) >= abs(obs)).mean())

p1, p0 = f.conv.mean(), c.conv.mean(); se = np.sqrt(p1*(1-p1)/n1+p0*(1-p0)/n0)
pool = u.conv.mean(); z = (p1-p0)/np.sqrt(pool*(1-pool)*(1/n1+1/n0))
R['conversion'] = dict(free=p1, control=p0, diff=p1-p0, lo=p1-p0-1.96*se, hi=p1-p0+1.96*se, p=2*(1-stats.norm.cdf(abs(z))), **{'rel_'+k: v for k, v in ratio_ci(f.conv, c.conv).items()})

fo, co = f[f.night_orders>0].night_orders, c[c.night_orders>0].night_orders
R['freq_among_orderers'] = {**diff_ci(fo, co), **{'rel_'+k: v for k, v in ratio_ci(fo, co).items()}, 'n_free': len(fo), 'n_control': len(co)}

def ratio_stat(d, num, den): return d[num].sum()/d[den].sum()
def cluster_boot(num, den, B=2000):
    A, Bc = f[['night_orders',num]].values, c[['night_orders',num]].values
    out = []
    for _ in range(B):
        a = A[rng.integers(0, len(A), len(A))]; b = Bc[rng.integers(0, len(Bc), len(Bc))]
        out.append(a[:,1].sum()/a[:,0].sum() - b[:,1].sum()/b[:,0].sum())
    est = f[num].sum()/f.night_orders.sum() - c[num].sum()/c.night_orders.sum()
    return dict(free=f[num].sum()/f.night_orders.sum(), control=c[num].sum()/c.night_orders.sum(), diff=est, lo=np.percentile(out,2.5), hi=np.percentile(out,97.5), p=float(2*min((np.array(out)<=0).mean(), (np.array(out)>=0).mean())))
R['aov_night'] = cluster_boot('night_gmv', 'night_orders')
R['margin_per_order_night_variable'] = cluster_boot('night_var_cm', 'night_orders')

R['margin_per_user_night_variable'] = {**diff_ci(f.night_var_cm, c.night_var_cm), **{'rel_'+k: v for k, v in ratio_ci(f.night_var_cm, c.night_var_cm).items()}}

m_c = c.night_var_cm.sum()/c.night_orders.sum(); o_f, o_c = f.night_orders.mean(), c.night_orders.mean()
fee_loss_per_order = c.night_fees.sum()/c.night_orders.sum() - f.night_fees.sum()/f.night_orders.sum()
R['decomposition_per_user'] = dict(volume_gain=(o_f-o_c)*m_c, fee_give_away=-o_f*fee_loss_per_order, total=f.night_var_cm.mean()-c.night_var_cm.mean(),
                                   margin_per_order_control=m_c, fee_per_order_control=c.night_fees.sum()/c.night_orders.sum())

R['day_orders_per_user'] = {**diff_ci(f.day_orders, c.day_orders), **{'rel_'+k: v for k, v in ratio_ci(f.day_orders, c.day_orders).items()}}
R['day_cm_per_user'] = diff_ci(f.day_var_cm, c.day_var_cm)
R['total_cm_per_user'] = diff_ci(f.night_var_cm+f.day_var_cm, c.night_var_cm+c.day_var_cm)

rows = []
for wk, g in w.groupby('wk'):
    a, b = g[g.experiment_group=='free_delivery'].night_orders, g[g.experiment_group=='control'].night_orders
    r = ratio_ci(a, b); d = diff_ci(a, b)
    ma = g[g.experiment_group=='free_delivery'].night_var_cm.mean(); mb = g[g.experiment_group=='control'].night_var_cm.mean()
    rows.append(dict(week=wk, free=a.mean(), control=b.mean(), lift=r['lift'], lo=r['lo'], hi=r['hi'], p=d['p'], cm_free=ma, cm_control=mb))
wk = pd.DataFrame(rows); wk.to_csv('outputs/exp_weekly_lift.csv', index=False)
w['treat'] = (w.experiment_group=='free_delivery').astype(int); w['uid'] = w.customer_id.astype('category').cat.codes
m = smf.ols('night_orders ~ treat*wk', data=w).fit(cov_type='cluster', cov_kwds={'groups': w.uid})
R['novelty_trend'] = dict(interaction_coef=m.params['treat:wk'], p=m.pvalues['treat:wk'], lo=m.conf_int().loc['treat:wk',0], hi=m.conf_int().loc['treat:wk',1])
def window(ws):
    g = w[w.wk.isin(ws)]; a = g[g.treat==1].groupby('uid').night_orders.sum(); b = g[g.treat==0].groupby('uid').night_orders.sum()
    return ratio_ci(a, b) | dict(p=diff_ci(a, b)['p'])
R['lift_weeks_1_2'], R['lift_weeks_3_4'], R['lift_weeks_5_8'], R['lift_week_8'] = window([1,2]), window([3,4]), window([5,6,7,8]), window([8])

cr = []
for city, g in u.groupby('city'):
    a, b = g[g.experiment_group=='free_delivery'], g[g.experiment_group=='control']
    r = ratio_ci(a.night_orders, b.night_orders); cr.append(dict(city=city, free=a.night_orders.mean(), control=b.night_orders.mean(), lift=r['lift'], lo=r['lo'], hi=r['hi'],
        cm_user_free=a.night_var_cm.mean(), cm_user_control=b.night_var_cm.mean()))
pd.DataFrame(cr).to_csv('outputs/exp_by_city.csv', index=False)

sd = u.night_orders.std(); mde = 2.8*sd*np.sqrt(1/n1+1/n0)
R['power'] = dict(sd=sd, mde_abs=mde, mde_rel=mde/c.night_orders.mean(), weekly_mde_rel_week8=2.8*w[w.wk==8].night_orders.std()*np.sqrt(1/n1+1/n0)/w[(w.wk==8)&(w.treat==0)].night_orders.mean())

pool = float(con.execute("select sum(store_night_cost) from store_nights").fetchone()[0])
def scen(name, orders, vcm_per_order, pool_cost): return dict(scenario=name, night_orders=orders, variable_cm=orders*vcm_per_order, store_cost=pool_cost, night_contribution=orders*vcm_per_order-pool_cost)
N = len(u); rows = []
rows.append(scen('Actual mix (50% free / 50% INR25 fee)', u.night_orders.sum(), u.night_var_cm.sum()/u.night_orders.sum(), pool))
rows.append(scen('Everyone pays INR25 night fee (control policy)', N*c.night_orders.mean(), c.night_var_cm.sum()/c.night_orders.sum(), pool))
rows.append(scen('Free night delivery for everyone', N*f.night_orders.mean(), f.night_var_cm.sum()/f.night_orders.sum(), pool))

g5 = w[w.wk>=5]; fo5 = g5[g5.treat==1].night_orders.mean()*8; co5 = g5[g5.treat==0].night_orders.mean()*8
R['steady_state_orders_per_user_8wk_equiv'] = dict(free=fo5, control=co5)
rows.append(scen('Steady-state (wk5-8 rates), INR25 fee, 4 cities', N*co5, m_c, pool))
rows.append(scen('Steady-state (wk5-8 rates), free for all', N*fo5, f.night_var_cm.sum()/f.night_orders.sum(), pool))

for keep in [['Bengaluru','Mumbai']]:
    uc = u[u.city.isin(keep)&(u.experiment_group=='control')]; n_all = u[u.city.isin(keep)]
    pc = float(con.execute(f"select sum(store_night_cost) from store_nights where city in {tuple(keep)}").fetchone()[0])
    vcm = uc.night_var_cm.sum()/uc.night_orders.sum()
    rows.append(scen('Bengaluru+Mumbai only, INR25 fee for all', len(n_all)*uc.night_orders.mean(), vcm, pc))
pd.DataFrame(rows).to_csv('outputs/policy_scenarios.csv', index=False)
R['scenarios'] = rows

u['treat'] = (u.experiment_group=='free_delivery').astype(int)
ma = smf.ols('night_orders ~ treat + pre_orders + tenure_days + C(city)', data=u).fit(cov_type='HC1')
base = ma.params['Intercept'] + ma.params['pre_orders']*u.pre_orders.mean() + ma.params['tenure_days']*u.tenure_days.mean()
R['adjusted_orders_per_user'] = dict(diff=ma.params['treat'], lo=ma.conf_int().loc['treat',0], hi=ma.conf_int().loc['treat',1], p=ma.pvalues['treat'], rel_vs_control_mean=ma.params['treat']/c.night_orders.mean())
mm = smf.ols('night_var_cm ~ treat + pre_orders + tenure_days + C(city)', data=u).fit(cov_type='HC1')
R['adjusted_margin_per_user'] = dict(diff=mm.params['treat'], lo=mm.conf_int().loc['treat',0], hi=mm.conf_int().loc['treat',1], p=mm.pvalues['treat'])
print('ADJUSTED', R['adjusted_orders_per_user'], R['adjusted_margin_per_user'])

json.dump(R, open('outputs/experiment_results.json', 'w'), indent=1, default=float)
print(json.dumps(R, indent=1, default=lambda x: round(float(x), 5)))
print(wk.round(4).to_string()); print(pd.DataFrame(cr).round(4).to_string()); print(pd.DataFrame(rows).round(0).to_string())
