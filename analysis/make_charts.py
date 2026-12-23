import json, pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.titlesize':10.5})
NAVY, RED, GREEN, GREY, BLUE, AMBER = '#0f1b3d', '#d64545', '#2e9e6a', '#9aa3b2', '#2b59d9', '#f2a900'
E = json.load(open('outputs/experiment_results.json')); Bn = json.load(open('outputs/bonus_results.json'))
ue = pd.read_csv('outputs/UE1.csv'); ue['band'] = ue.hour_band.str[2:]

fig, ax = plt.subplots(figsize=(7.2, 3.3))
x = np.arange(len(ue)); cm = ue.contribution_margin
ax.bar(x, cm, color=[RED if v < 0 else GREEN for v in cm], width=.6)
for i, v in enumerate(cm): ax.text(i, v + (4 if v >= 0 else -9), f"{v:+.1f}", ha='center', fontsize=9, fontweight='bold')
ax.axhline(0, color=NAVY, lw=.8); ax.set_xticks(x); ax.set_xticklabels(ue.band, fontsize=8); ax.set_ylabel('INR per order')
ax.set_title('Contribution margin per order by hour band (since launch)'); ax.set_ylim(-45, 120)
plt.tight_layout(); plt.savefig('report/figs/cm_by_band.png', dpi=200); plt.close()

fig, ax = plt.subplots(figsize=(7.2, 3.4)); b = ue.set_index('hour_band')
night, day = b.loc['1 Night (00-04)'], b.loc['3 Afternoon (12-17)']
items = ['net_revenue', 'rider', 'packaging', 'night_store', 'contribution_margin']; labels = ['Net revenue', 'Rider', 'Packaging', 'Night store', 'Contribution margin']
w = .36; xs = np.arange(len(items))
ax.bar(xs - w/2, [night[i] for i in items], w, color=NAVY, label='Night (00-04)'); ax.bar(xs + w/2, [day[i] for i in items], w, color=GREY, label='Afternoon (12-17)')
for i, k in enumerate(items):
    ax.text(i - w/2, night[k] + (3 if night[k] >= 0 else -11), f"{night[k]:.0f}", ha='center', fontsize=8); ax.text(i + w/2, day[k] + 3, f"{day[k]:.0f}", ha='center', fontsize=8)
ax.axhline(0, color='k', lw=.6); ax.set_xticks(xs); ax.set_xticklabels(labels); ax.set_ylabel('INR per order'); ax.set_ylim(-35, 160); ax.legend(frameon=False)
ax.set_title('Night earns less per order and carries INR 58 rider + INR 70 store cost')
plt.tight_layout(); plt.savefig('report/figs/buildup.png', dpi=200); plt.close()

c = pd.read_csv('outputs/UE4.csv').sort_values('orders_per_store_night')
fig, ax = plt.subplots(figsize=(7.2, 3.0)); y = np.arange(len(c))
ax.barh(y, c.orders_per_store_night, color=[RED if a < b - 3 else AMBER for a, b in zip(c.orders_per_store_night, c.breakeven_orders_per_store_night)], height=.55)
ax.plot(c.breakeven_orders_per_store_night, y, 'k|', ms=22, mew=2); ax.set_yticks(y); ax.set_yticklabels(c.city)
for i, r in enumerate(c.itertuples()): ax.text(max(r.orders_per_store_night, r.breakeven_orders_per_store_night) + 1.5, i, f"{r.orders_per_store_night:.1f} orders/store-night  (P&L {r.night_contribution_total/1000:+.0f}k)", va='center', fontsize=8)
ax.set_xlim(0, 75); ax.set_xlabel('Night orders per store per night   (black tick = break-even, about 47)'); ax.set_title('Night volume per store vs break-even, by city')
plt.tight_layout(); plt.savefig('report/figs/city_breakeven.png', dpi=200); plt.close()

wk = pd.read_csv('outputs/exp_weekly_lift.csv')
fig, ax = plt.subplots(figsize=(7.2, 3.2))
ax.fill_between(wk.week, wk.lo*100, wk.hi*100, color=BLUE, alpha=.15); ax.plot(wk.week, wk.lift*100, 'o-', color=BLUE, lw=2)
ax.axhline(0, color='k', lw=.7); ax.set_xlabel('Week since launch'); ax.set_ylabel('Lift in night orders per user (%)')
for r in wk.itertuples(): ax.text(r.week, r.lift*100 + 4, f"{r.lift*100:+.0f}%", ha='center', fontsize=8)
ax.set_title(f'Free-delivery lift fades: {wk.lift.iloc[0]*100:+.0f}% in week 1 to {(0 if abs(wk.lift.iloc[-1]*100)<0.5 else wk.lift.iloc[-1]*100):+.0f}% by week 8 (95% CI shaded)'); ax.set_xticks(wk.week)
plt.tight_layout(); plt.savefig('report/figs/novelty.png', dpi=200); plt.close()

d = E['decomposition_per_user']
fig, ax = plt.subplots(figsize=(7.2, 2.9)); vals = [d['volume_gain'], d['fee_give_away'], d['total']]; labs = ['Extra orders\n(+0.097 per user)', 'Fee given away\n(INR 25 on every order)', 'Net change in\nmargin per user']
ax.bar(labs, vals, color=[GREEN, RED, NAVY], width=.5)
for i, v in enumerate(vals): ax.text(i, v + (.6 if v >= 0 else -1.6), f"{v:+.1f}", ha='center', fontweight='bold')
ax.axhline(0, color='k', lw=.6); ax.set_ylabel('INR per assigned user (8 weeks)'); ax.set_title('Free delivery: INR 6 of extra margin, INR 19 of fees given away'); ax.set_ylim(-24, 10)
plt.tight_layout(); plt.savefig('report/figs/exp_margin.png', dpi=200); plt.close()

s = pd.read_csv('outputs/forecast_weekly_total.csv')
import duckdb
con = duckdb.connect('outputs/zippto.duckdb', read_only=True)
h = con.sql("select cast(date_diff('day', date '2026-09-28', order_date)//7 as int)+1 as wk, count(*) n from fact_orders where since_launch and is_night group by 1 order by 1").df()
fig, ax = plt.subplots(figsize=(7.2, 3.0))
ax.plot(h.wk, h.n, 'o-', color=NAVY, label='Actual (weekly night orders)')
ax.plot(s.week + 8, s.forecast, 's--', color=AMBER, label='Forecast'); ax.fill_between(s.week + 8, s.lo80, s.hi80, color=AMBER, alpha=.25, label='80% interval')
ax.set_xlabel('Week since launch'); ax.set_ylabel('Night orders'); ax.set_ylim(0, 4500); ax.legend(frameon=False, loc='lower right'); ax.set_title(f'Night demand is flat at about {s.forecast.iloc[0]:,.0f} orders per week')
plt.tight_layout(); plt.savefig('report/figs/forecast.png', dpi=200); plt.close()
print('ok')
