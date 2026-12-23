import sys
import pandas as pd, numpy as np, streamlit as st, plotly.express as px, plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title='Zippto Night Owl', page_icon='🦉', layout='wide')
HERE = Path(__file__).parent
st.markdown('<style>[data-testid="stMetricValue"]{font-size:1.6rem;} [data-testid="stMetricValue"] div{overflow:visible;text-overflow:clip;}</style>', unsafe_allow_html=True)
BAND_ORDER = ['1 Night (00-04)', '2 Morning (06-12)', '3 Afternoon (12-17)', '4 Evening (17-22)', '5 Late evening (22-24)']

@st.cache_data
def load():
    d = pd.read_parquet(HERE / 'dashboard_data.parquet'); u = pd.read_parquet(HERE / 'exp_users.parquet')
    d['order_date'] = pd.to_datetime(d.order_date); d['cm'] = d.variable_cm - d.night_store_cost
    d['week_start'] = pd.Timestamp('2026-08-03') + pd.to_timedelta((d.week_no - 1) * 7, unit='D')
    return d, u
d, users = load()

st.sidebar.title('Filters')
cities = st.sidebar.multiselect('City', sorted(d.city.unique()), default=sorted(d.city.unique()))
bands = st.sidebar.multiselect('Hour band (IST)', BAND_ORDER, default=BAND_ORDER)
wk = st.sidebar.slider('Week (1 = 3 Aug; night launched in week 9)', 1, 16, (1, 16))
groups = st.sidebar.multiselect('Experiment group', ['control', 'free_delivery'], default=['control', 'free_delivery'],
                                help='Customer-level assignment. Free delivery only applies to night orders since launch.')
st.sidebar.caption('Night = 00:00-03:59 IST. Margin per order = 22% of (GMV - discount) + delivery fee - rider - packaging - night store cost (allocated over city-week night orders).')
f = d[d.city.isin(cities) & d.hour_band.isin(bands) & d.week_no.between(*wk) & d.experiment_group.isin(groups)]

def kpis(x):
    n = len(x)
    if n == 0: return dict(orders=0, gmv=0, aov=np.nan, cm=np.nan, repeat=np.nan, ontime=np.nan, refund=np.nan)
    per = x.groupby('customer_id').size()
    return dict(orders=n, gmv=x.gmv.sum(), aov=x.gmv.mean(), cm=x.cm.sum() / n, repeat=(per >= 2).mean(), ontime=x.on_time.mean(), refund=x.refund_gmv.sum() / x.gmv.sum())

st.title('🦉 Zippto Night Owl: are late-night orders making or losing money?')
k = kpis(f)
c = st.columns(6)
c[0].metric('Orders', f"{k['orders']:,}"); c[1].metric('GMV (INR)', f"{k['gmv']/1e7:,.2f} Cr"); c[2].metric('AOV (INR)', f"{k['aov']:,.0f}")
c[3].metric('Margin / order (INR)', f"{k['cm']:,.1f}"); c[4].metric('Repeat rate (2+ orders)', f"{k['repeat']*100:,.1f}%"); c[5].metric('On-time %', f"{k['ontime']*100:,.1f}%")
st.caption(f"{len(f):,} orders in view. Refund rate in view: {k['refund']*100:.2f}% of GMV.  Repeat rate = share of customers in the filtered view with 2+ orders.")

t1, t2, t3, t4, t6, t5 = st.tabs(['Trend', 'Unit economics', 'Drill-down', 'Experiment', 'Ask the data', 'About the data'])

NO_DATA = 'No orders match these filters. Select at least one city, hour band and group.'

with t1:
  if f.empty: st.info(NO_DATA)
  else:
    w = f.assign(period=np.where(f.is_night, 'Night', 'Day')).groupby(['week_start', 'period']).agg(orders=('gmv', 'size'), cm=('cm', 'sum'), gmv=('gmv', 'sum')).reset_index()
    w['margin_per_order'] = w.cm / w.orders
    a, b = st.columns(2)
    a.plotly_chart(px.line(w, x='week_start', y='orders', color='period', markers=True, title='Orders per week', color_discrete_map={'Night': '#0f1b3d', 'Day': '#9aa3b2'}), use_container_width=True)
    b.plotly_chart(px.line(w, x='week_start', y='margin_per_order', color='period', markers=True, title='Margin per order (INR)', color_discrete_map={'Night': '#d64545', 'Day': '#2e9e6a'}), use_container_width=True)
    h = f.groupby('hr').agg(orders=('gmv', 'size'), cm=('cm', 'sum')).reset_index(); h['margin_per_order'] = h.cm / h.orders
    st.plotly_chart(px.bar(h, x='hr', y='orders', title='Orders by hour of day (IST)', labels={'hr': 'Hour'}).update_traces(marker_color='#2b59d9'), use_container_width=True)

with t2:
  if f.empty: st.info(NO_DATA)
  else:
    g = f.groupby('hour_band').agg(orders=('gmv', 'size'), gmv=('gmv', 'sum'), discount=('discount', 'sum'), fee=('delivery_fee', 'sum'), net_rev=('net_revenue', 'sum'),
                                   rider=('rider_cost', 'sum'), pack=('packaging_cost', 'sum'), store=('night_store_cost', 'sum'), cm=('cm', 'sum')).reindex([b for b in BAND_ORDER if b in f.hour_band.unique()])
    pr = (g.drop(columns=['orders']).div(g.orders, axis=0)).round(2); pr.insert(0, 'orders', g.orders)
    pr.columns = ['Orders', 'GMV', 'Discount', 'Delivery fee', 'Net revenue', 'Rider', 'Packaging', 'Night store', 'Margin / order']
    st.subheader('Margin build-up per order (INR)'); st.dataframe(pr, use_container_width=True)
    m = f.groupby(['city', 'hour_band']).apply(lambda x: x.cm.sum() / len(x), include_groups=False).reset_index(name='margin_per_order')
    st.plotly_chart(px.bar(m, x='hour_band', y='margin_per_order', color='city', barmode='group', title='Margin per order by hour band and city (INR)', category_orders={'hour_band': BAND_ORDER}), use_container_width=True)

with t3:
  if f.empty: st.info(NO_DATA)
  else:
    st.subheader('Drill-down: City → Store → Hour')
    def table(x, by):
        t = x.groupby(by).agg(orders=('gmv', 'size'), gmv=('gmv', 'sum'), aov=('gmv', 'mean'), cm_total=('cm', 'sum'), ontime=('on_time', 'mean')).reset_index()
        t['margin_per_order'] = t.cm_total / t.orders; t['on_time_%'] = t.ontime * 100
        return t.drop(columns=['ontime']).round(2)
    st.markdown('**1. By city**'); st.dataframe(table(f, 'city'), use_container_width=True, hide_index=True)
    sel = st.selectbox('Drill into city', ['(all)'] + sorted(f.city.unique()))
    if sel != '(all)':
        fc = f[f.city == sel]; st.markdown(f'**2. Stores in {sel}**'); st.dataframe(table(fc, 'store_id'), use_container_width=True, hide_index=True)
        st2 = st.selectbox('Drill into store', ['(all)'] + sorted(fc.store_id.unique()))
        fs = fc if st2 == '(all)' else fc[fc.store_id == st2]
        st.markdown(f'**3. Hours ({st2})**'); th = table(fs, 'hr'); st.dataframe(th, use_container_width=True, hide_index=True)
        st.plotly_chart(px.bar(th, x='hr', y='margin_per_order', title='Margin per order by hour (INR)').update_traces(marker_color='#2b59d9'), use_container_width=True)

with t4:
    st.subheader('Free-delivery experiment (night orders per assigned user, since launch)')
    e = d[d.since_launch & d.is_night & d.city.isin(cities) & d.experiment_group.isin(['control', 'free_delivery'])]
    e = e[e.week_no.between(*wk)]
    if e.experiment_group.nunique() < 2:
        st.info('No experiment data for these filters. Pick at least one city and include week 9 or later.')
    else:
        uu = users[users.city.isin(cities)]; nus = uu.groupby('experiment_group').size()
        ew = e.groupby(['week_no', 'experiment_group']).size().reset_index(name='orders'); ew['per_user'] = ew.apply(lambda r: r.orders / nus[r.experiment_group], axis=1)
        ew['week_since_launch'] = ew.week_no - 8
        st.plotly_chart(px.line(ew, x='week_since_launch', y='per_user', color='experiment_group', markers=True, title='Night orders per assigned user per week', color_discrete_map={'control': '#0f1b3d', 'free_delivery': '#2b59d9'}), use_container_width=True)
        p = ew.pivot(index='week_since_launch', columns='experiment_group', values='per_user'); p['lift_%'] = (p.free_delivery / p.control - 1) * 100
        s = e.groupby('experiment_group').agg(orders=('gmv', 'size'), aov=('gmv', 'mean'), var_cm=('variable_cm', 'sum')); s['users'] = nus
        s['orders_per_user'] = s.orders / s.users; s['variable_margin_per_user'] = s.var_cm / s.users
        a, b = st.columns(2); a.dataframe(s.round(3)); b.dataframe(p.round(4))
        st.caption('Lift fades from about +37% (week 1) to about 0% (week 8) while free delivery gives away INR 25 per order. See the report for confidence intervals.')

from ask_data import run_question, get_secrets, DEFAULT_ENV_PATHS, REFUSAL
OFF_TOPIC_HELP = f'{REFUSAL} For example: "Which city has the lowest margin per night order?"'
MAX_QUESTIONS = 15
with t6:
    st.subheader('Ask the data')
    ans = pd.read_csv(HERE / 'answers.csv')
    pick = st.selectbox('Pick one of the 12 business questions', ans.question)
    row = ans[ans.question == pick].iloc[0]; st.success(row.answer); st.code(row['query'], language='sql')
    st.markdown('**Or ask your own question in plain English.** The AI writes a read-only SQL query, you can see it, and it runs on the same clean data as the rest of the dashboard.')
    q = st.text_input('e.g. Which hour has the lowest margin per night order in Mumbai?')
    if q:
        try: sts = dict(st.secrets)
        except Exception: sts = {}
        secrets = get_secrets(sts)
        st.session_state.setdefault('n_asked', 0); st.session_state.setdefault('last_q', None)
        if q != st.session_state.last_q: st.session_state.n_asked += 1; st.session_state.last_q = q
        if st.session_state.n_asked > MAX_QUESTIONS:
            st.warning(f'Question limit reached ({MAX_QUESTIONS} per session) to protect the API key. Refresh the page to continue.'); st.stop()
        try:
            with st.spinner('Thinking...'):
                r = run_question(q, secrets, d.assign(order_date=d.order_date.dt.date))
            if r['status'] == 'no_duckdb':
                st.error('The `duckdb` package is not installed in the Python that is running this app. Run the command below, then restart the app.')
                st.code(f'"{sys.executable}" -m pip install duckdb', language='bash')
            elif r['status'] == 'no_key':
                st.info('Free-text questions are switched off (no API key configured). Use the 12 questions above.')
                with st.expander('Why is this off?'):
                    st.markdown('No `GEMINI_API_KEY` was found. Locally: create a file named `.env` in the project folder containing `GEMINI_API_KEY=your-key`, then restart the app and refresh the page. Online: add it under Settings -> Secrets. I looked in:')
                    st.code('\n'.join(DEFAULT_ENV_PATHS))
            elif r['status'] == 'blocked':
                st.code(r['sql'], language='sql'); st.error('Blocked: only a single read-only SELECT is allowed.')
            elif r['status'] == 'ok':
                if r.get('text'): st.success(r['text'])
                else: st.warning('Could not write a text answer this time. The table below still has the result.')
                st.dataframe(r['result'].head(200), use_container_width=True)
                with st.expander('Show the SQL the AI wrote'): st.code(r['sql'], language='sql')
            else: st.info(OFF_TOPIC_HELP)
        except RuntimeError as ex: st.error(str(ex))  # setup, quota and API messages written for the user
        except Exception as ex:
            if str(ex) == REFUSAL: st.info(OFF_TOPIC_HELP)
            else:
                st.warning('I could not answer that one. Please rephrase your question about the order data.')
                with st.expander('Technical details'): st.code(f'{type(ex).__name__}: {ex}')

with t5:
    st.markdown("""**Cleaning applied** (see `sql/01_clean.sql`): 3,702 duplicate rows removed, 13 city spellings mapped to 4 cities via the store table,
102,224 legacy POS rows converted from UTC to IST (+5:30) so the midnight window is correct, 900 test orders excluded, cancelled orders excluded, refunds linked to their original order.
Costs: rider cost by hour, INR 7 packaging, INR 2,300 per night-enabled store per night (16 stores x 56 nights, incl. nights with no orders) spread over city-week night orders.""")
