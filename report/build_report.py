import json, argparse, textwrap, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, Preformatted, KeepTogether
from PIL import Image as PI
ap = argparse.ArgumentParser(); ap.add_argument('--dashboard-url', default='[add Streamlit URL after deploying]'); ap.add_argument('--repo-url', default='[add GitHub repo URL]'); a = ap.parse_args()
O = 'outputs/'; E = json.load(open(O+'experiment_results.json')); Bn = json.load(open(O+'bonus_results.json'))
ans = pd.read_csv(O+'answer_table.csv'); ue = pd.read_csv(O+'UE1.csv'); ue3 = pd.read_csv(O+'UE3.csv').iloc[0]; ue4 = pd.read_csv(O+'UE4.csv'); ue6 = pd.read_csv(O+'UE6.csv')
wk = pd.read_csv(O+'exp_weekly_lift.csv'); sc = pd.read_csv(O+'policy_scenarios.csv'); city = pd.read_csv(O+'exp_by_city.csv'); q7 = pd.read_csv(O+'Q7_result.csv').set_index('city')
dq = {k: pd.read_csv(O+f'DQ{k}.csv') for k in ['02','04','05','06','07','08','09','10']}
NAVY = colors.HexColor('#0f1b3d'); BLUE = colors.HexColor('#2b59d9'); GREY = colors.HexColor('#f1f3f8'); LINE = colors.HexColor('#cfd5e3')
RED = colors.HexColor('#c0392b'); GREEN = colors.HexColor('#1e8e5a'); AMBER = colors.HexColor('#fff4d6'); PALE = colors.HexColor('#eaf0ff')
ss = getSampleStyleSheet()
B = ParagraphStyle('B', parent=ss['Normal'], fontName='Helvetica', fontSize=9.6, leading=13.2, spaceAfter=4)
SM = ParagraphStyle('SM', parent=B, fontSize=8, leading=10.3, spaceAfter=2, textColor=colors.HexColor('#555a66'))
H1 = ParagraphStyle('H1', parent=B, fontName='Helvetica-Bold', fontSize=16, leading=19, textColor=NAVY, spaceBefore=2, spaceAfter=5, keepWithNext=1)
H2 = ParagraphStyle('H2', parent=B, fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=3, keepWithNext=1)
C = ParagraphStyle('C', parent=SM, fontSize=8.4, leading=10.6, textColor=colors.black); CB = ParagraphStyle('CB', parent=C, fontName='Helvetica-Bold')
BUL = ParagraphStyle('BUL', parent=B, leftIndent=11, bulletIndent=1, spaceAfter=2.5)
BIG = ParagraphStyle('BIG', parent=B, fontName='Helvetica-Bold', fontSize=21, leading=24, alignment=1, spaceAfter=0)
TILE = ParagraphStyle('TILE', parent=B, fontSize=8.2, leading=10.2, alignment=1, textColor=colors.HexColor('#333a4a'), spaceAfter=0)
MONO = ParagraphStyle('MONO', parent=B, fontName='Courier', fontSize=6.4, leading=7.6, spaceAfter=0)
inr = lambda x, d=0: f"{'-' if x < 0 else ''}INR {abs(x):,.{d}f}"
def pct(x, d=1):
    v = round(x*100, d); return f"{0:.{d}f}%" if v == 0 else f"{v:+.{d}f}%"
def bullets(items): return [Paragraph(t, BUL, bulletText='\u2022') for t in items]
def callout(text, bg=PALE, bar=BLUE):
    t = Table([[Paragraph(text, B)]], colWidths=[174*mm]); t.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), bg), ('LINEBEFORE', (0,0), (0,-1), 3.2, bar), ('LEFTPADDING', (0,0), (-1,-1), 8), ('RIGHTPADDING', (0,0), (-1,-1), 8), ('TOPPADDING', (0,0), (-1,-1), 5), ('BOTTOMPADDING', (0,0), (-1,-1), 3)])); return t
def tiles(items):
    cells = [[Paragraph(f'<font color="{c}">{big}</font>', BIG) for big, _, c in items], [Paragraph(sub, TILE) for _, sub, _ in items]]
    t = Table(cells, colWidths=[43.5*mm]*len(items)); t.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), GREY), ('BOX', (0,0), (-1,-1), .5, LINE), ('INNERGRID', (0,0), (-1,-1), .5, colors.white), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('TOPPADDING', (0,0), (-1,0), 7), ('BOTTOMPADDING', (0,1), (-1,1), 7)])); return t
def tbl(rows, widths, fs=None):
    data = [[Paragraph(str(c), CB if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w*mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('LINEBELOW', (0,0), (-1,-1), .3, LINE), ('BACKGROUND', (0,0), (-1,0), GREY), ('LINEBELOW', (0,0), (-1,0), .8, NAVY), ('TOPPADDING', (0,0), (-1,-1), 2.5), ('BOTTOMPADDING', (0,0), (-1,-1), 2.5), ('LEFTPADDING', (0,0), (-1,-1), 3), ('RIGHTPADDING', (0,0), (-1,-1), 3)])); return t
def fig(name, w=165):
    im = PI.open(f'report/figs/{name}'); return Image(f'report/figs/{name}', width=w*mm, height=w*mm*im.height/im.width)
def banner(title, sub):
    t = Table([[Paragraph(f'<font color="white"><b>{title}</b></font>', ParagraphStyle('x', parent=B, fontSize=19, leading=22, spaceAfter=2))], [Paragraph(f'<font color="#c9d4f5">{sub}</font>', ParagraphStyle('y', parent=B, fontSize=9.4, leading=12, spaceAfter=0))]], colWidths=[174*mm])
    t.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), NAVY), ('LEFTPADDING', (0,0), (-1,-1), 10), ('TOPPADDING', (0,0), (0,0), 8), ('BOTTOMPADDING', (0,-1), (-1,-1), 8)])); return t
def wrap_sql(q):
    out = []
    for l in q.split('\n'):
        if l.strip().startswith('--') or not l.strip(): continue
        ind = len(l) - len(l.lstrip()); out += textwrap.wrap(l.rstrip(), width=150, subsequent_indent=' '*(ind+4), break_long_words=False)
    return '\n'.join(out)
def footer(canvas, doc):
    canvas.saveState(); canvas.setFont('Helvetica', 7); canvas.setFillColor(colors.grey)
    canvas.drawString(18*mm, 9*mm, 'Zippto Night Owl | Data Analyst (Gen AI) | India AI Open Round 2'); canvas.drawRightString(192*mm, 9*mm, f'Page {doc.page}'); canvas.restoreState()

o = E['orders_per_user']; cv = E['conversion']; mu = E['margin_per_user_night_variable']; mo = E['margin_per_order_night_variable']; dc = E['decomposition_per_user']; fq = E['freq_among_orderers']
night = ue[ue.hour_band.str.startswith('1')].iloc[0]; dd = ue[~ue.hour_band.str.startswith('1')]; day_cm = (dd.contribution_margin*dd.orders).sum()/dd.orders.sum()
n_total = ue3.night_contribution_total; ann = n_total*52/8
bm = sc[sc.scenario.str.startswith('Bengaluru')].iloc[0]; allc = sc[sc.scenario.str.startswith('Everyone')].iloc[0]; w1, w8 = wk.iloc[0], wk.iloc[-1]
u4 = ue4.set_index('city'); r6 = ue6.set_index('period'); A = ans.set_index('q').answer
S = []

S += [banner('Should Zippto keep delivering at night?', 'CFO memo | Data from 3 Aug to 22 Nov 2026 | 8 weeks of night delivery in 4 cities | clean delivered orders only'), Spacer(1, 5),
      callout('<b>Short answer: not the way it runs today.</b> Night orders lose money, and free delivery makes the loss bigger. Keep night delivery only where it nearly pays for itself (Bengaluru and Mumbai), and charge the INR 25 fee to everyone.', AMBER, colors.HexColor('#e0a100')), Spacer(1, 5),
      tiles([(inr(night.contribution_margin,1).replace('INR ','INR '), f'profit per <b>night</b> order<br/>(a day order earns +{inr(day_cm,0)})', '#c0392b'), (inr(n_total/1e5,1)+' lakh', f'night profit over 8 weeks<br/>(about {inr(ann/1e5,0)} lakh a year)', '#c0392b'),
             (pct(o['rel_lift']), f'more night orders from<br/>free delivery...', '#1e8e5a'), (inr(mu['diff'],1), 'profit per customer from free delivery: <b>it loses money</b>', '#c0392b')]), Spacer(1, 6),
      Paragraph('What I recommend', H2)]
S += bullets(['<b>Stop free night delivery now.</b> Charge the INR 25 night fee to everyone.',
              '<b>Keep night open in Bengaluru and Mumbai only</b>, as a 4-week trial. Close it there too if a store stays below about 37 orders a night.',
              '<b>Pause night in Gurugram and Hyderabad.</b> They cause 84% of the loss. (Or test running 2 stores instead of 4.)'])
S += [Paragraph('Why: three pieces of evidence', H2),
      Paragraph(f'<b>1. Each night order loses money.</b> A night order brings in about INR {night.net_revenue:.0f} but costs INR 58 for the rider (day: INR 34) and INR 7 packaging, and carries INR {night.night_store:.0f} of fixed store cost. '
                f'Stores need about {ue3.breakeven_orders_per_store_night:.0f} orders a night to break even and get {ue3.orders_per_store_night:.0f} (Bengaluru {u4.loc["Bengaluru","orders_per_store_night"]:.0f}, Mumbai {u4.loc["Mumbai","orders_per_store_night"]:.0f}, Gurugram {u4.loc["Gurugram","orders_per_store_night"]:.0f}, Hyderabad {u4.loc["Hyderabad","orders_per_store_night"]:.0f}).', B),
      Paragraph(f'<b>2. Free delivery buys orders at a loss, and the extra orders fade.</b> In a fair random test of 42,000 customers, free delivery added {pct(o["rel_lift"])} night orders (range {pct(o["rel_lo"],0)} to {pct(o["rel_hi"],0)}). '
                f'But every order gave away INR 25, so profit per customer fell by INR {-mu["diff"]:.1f} ({pct(mu["rel_lift"],0)}). No new customers were won ({cv["free"]*100:.1f}% vs {cv["control"]*100:.1f}% ordered at night); existing ones just ordered more. The boost shrank from {pct(w1.lift,0)} in week 1 to {pct(w8.lift,0)} in week 8.', B),
      Paragraph(f'<b>3. The "habit" idea is not visible in the data.</b> Customers who pay the fee order at a flat rate every week ({wk.control.iloc[0]:.3f} to {wk.control.iloc[-1]:.3f} orders per person), not a growing one. Night customers also do not order more by day. '
                f'They are loyal ({A["Q8"].split("%")[0]}% reorder at night) but few: about {8968/42000*100:.0f}% of customers.', B),
      Paragraph('What could make me wrong', H2)]
S += bullets(['Only 8 weeks of data: a habit could build more slowly. (But the free group drifts back to normal, and the paying group is flat.)',
              f'The Bengaluru + Mumbai result ({inr(bm.night_contribution/1e5,1).replace("INR ","+INR ")} lakh per 8 weeks, vs {inr(n_total/1e5,1)} lakh today) is a <b>model</b>, not something we saw happen.',
              f'Refunds are higher at night (2.7% vs 1.8%). Counting them makes night worse by a further INR {r6.loc["night","cm_headline"]-r6.loc["night","cm_refund_at_22pct"]:.0f} to {r6.loc["night","cm_headline"]-r6.loc["night","cm_refund_at_100pct"]:.0f} per order.',
              'If part of the store cost is shared with daytime work, the night loss is a bit overstated.'])
S += [PageBreak()]

S += [Paragraph('The 12 questions and their answers', H1),
      callout('<b>In one line:</b> every answer below comes from a query in the repo (shown at the end) and was checked a second time with separate code. "Night" means 12:00 AM to 3:59 AM India time. "Since launch" means from 28 Sep 2026.'), Spacer(1, 4)]
plain = {'Q1': 'Delivered orders after cleaning', 'Q2': 'Money by city (net GMV = sales minus refunds)', 'Q3': 'Night share of all orders', 'Q4': 'Average basket size (AOV)', 'Q5': 'Delivered on time', 'Q6': 'Profit per order',
         'Q7': 'City losing most per night order', 'Q8': 'Night customers who ordered again', 'Q9': 'Refund rate (refunds as % of sales)', 'Q10': 'Duplicate rows removed', 'Q11': 'Rows with UTC (wrong-clock) timestamps', 'Q12': 'Free-delivery test: night orders per customer'}
rows = [['#', 'What it asks', 'Answer']] + [[r.q[1:], plain[r.q], f'<b>{r.answer}</b>'] for r in ans.itertuples()]
S += [tbl(rows, [8, 56, 110]), Spacer(1, 5),
      Paragraph('<b>How to read these:</b> Q6 is profit after the rider, packaging and night-store costs from the cost sheet (store cost is counted even on nights with no orders). Q8 counts night orders only. Q9 pins each refund to the period of its original order. Q10 is 3,579 order rows plus 123 refund rows. Q12 divides by every customer in the group, including those who never ordered at night.', SM)]
S += [Paragraph('How the data was cleaned', H1),
      callout('<b>In one line:</b> the raw file had six problems. Left alone, they would have double-counted orders and put thousands of orders in the wrong time slot.'), Spacer(1, 4)]
d2, d4, d5, d6, d7, d8, d10 = dq['02'].iloc[0], dq['04'].iloc[0], dq['05'], dq['06'].iloc[0], dq['07'].iloc[0], dq['08'].iloc[0], dq['10'].iloc[0]
n_cancel = int(dq['09'][dq['09'].status == 'CANCELLED'].rows.iloc[0])
rows = [['Problem', 'What it meant', 'Rows', 'Fix'],
 ['Duplicates', 'Same order recorded twice (app and old POS system)', f"{int(d2.duplicate_rows_removed):,}", 'Keep one copy of each order'],
 ['City spellings', 'Bangalore, BLR, Bengaluru... 13 spellings for 4 cities', f"{int(d4.rows_with_non_canonical_city):,}", 'Take the city from the store instead'],
 ['Two clocks', 'Old POS saved UTC time, app saved India time (5 h 30 min apart)', f"{int(d5[d5.source_system=='legacy_pos'].rows.iloc[0]):,}", f'Add 5 h 30 min. Without this, {int(d6.orders_misclassified_night_vs_day):,} orders land in the wrong day/night slot'],
 ['Refunds as rows', 'A refund is a separate row with a minus amount', f"{int(d7.refund_rows_raw):,}", 'Link each to its original order; never count as an order'],
 ['Test orders', 'Fake orders by the QA tester', f"{int(d8.test_rows_raw)}", 'Remove'],
 ['Cancelled orders', 'Never delivered', f"{n_cancel:,}", 'Out of scope']]
S += [tbl(rows, [27, 62, 18, 67]), Spacer(1, 4),
      Paragraph(f'<b>Rows:</b> {int(d10.raw_rows):,} raw  &gt;  {int(d10.after_dedupe):,} without duplicates  &gt;  {int(d10.minus_refund_rows):,} without refund rows  &gt;  {int(d10.minus_cancelled):,} delivered  &gt;  <b>{int(d10.minus_test_equals_clean_delivered):,} clean orders</b>.', B),
      PageBreak()]

S += [Paragraph('Do night orders make money?', H1),
      callout(f'<b>No.</b> A night order loses about {inr(-night.contribution_margin,1)}. A daytime order earns INR 90 to 99. The reason is two costs that night carries and day does not: a higher rider cost and a fixed store cost that few orders share.', AMBER, colors.HexColor('#e0a100')), Spacer(1, 4),
      Paragraph('How profit per order is built (average order, since launch)', H2)]
S += bullets([f'<b>Start:</b> the customer\'s basket is worth about INR {night.gmv:.0f}. Zippto keeps 22% after discounts, plus the delivery fee, which gives <b>INR {night.net_revenue:.0f}</b> of revenue.',
              '<b>Subtract</b> the rider (INR 58 at night vs INR 34 by day), packaging (INR 7), and the night store cost.',
              f'<b>Night store cost:</b> INR 2,300 per store per night for all 16 stores over 56 nights = INR 20.6 lakh, whether or not anyone orders. That is INR {night.night_store:.0f} for each night order. Result: <b>{inr(night.contribution_margin,1)}</b>.'])
S += [fig('buildup.png', 150)]
rows = [['Time of day', 'Orders', 'Revenue', 'Rider', 'Packaging', 'Night store', 'Profit / order']]
for r in ue.itertuples(): rows.append([r.hour_band[2:], f"{int(r.orders):,}", f"{r.net_revenue:.0f}", f"{r.rider:.0f}", f"{r.packaging:.0f}", f"{r.night_store:.0f}", f"<b>{r.contribution_margin:+.1f}</b>"])
S += [tbl(rows, [42, 20, 22, 20, 22, 24, 24]), Paragraph('All in INR per order. Revenue is lower at night because half of customers got free delivery.', SM),
      Paragraph('It depends heavily on the city', H2), fig('city_breakeven.png', 150)]
S += [Paragraph(f'Every city earns about the same INR 48 to 50 per night order before store cost. What differs is how many orders each store gets. Bengaluru and Mumbai come close to break-even; Gurugram and Hyderabad are far away (about 23 orders vs 47 needed). Hyderabad and Gurugram together make up 84% of the {inr(-n_total/1e5,1).replace("INR ","INR ")} lakh loss.', B),
      PageBreak()]

S += [Paragraph('Did free delivery work?', H1),
      callout(f'<b>No.</b> It made existing night customers order {pct(fq["rel_lift"],0)} more often, but at INR 25 less per order. Profit per customer fell, and the extra orders faded week by week.', AMBER, colors.HexColor('#e0a100')), Spacer(1, 4),
      Paragraph('The test, in simple words', H2),
      Paragraph('At launch, Zippto randomly gave half of its 42,000 customers free night delivery (21,098 customers) and left the other half paying INR 25 (20,902 customers). Because the split was random, any gap between the two groups was caused by free delivery. We checked the split was fair: group sizes, past ordering, and city mix all matched.', B),
      tiles([(pct(o['rel_lift']), 'night orders per customer<br/>(free vs paying)', '#1e8e5a'), (f"{cv['free']*100:.1f}% vs {cv['control']*100:.1f}%", 'customers who ordered at night<br/>(no real difference)', '#555a66'), (inr(mu['diff'],1), 'profit per customer<br/>from free delivery', '#c0392b'), (f"{pct(w1.lift,0)} to {pct(w8.lift,0)}", 'boost in week 1 vs week 8<br/>(it fades)', '#c0392b')]), Spacer(1, 5),
      Paragraph('The boost fades over the 8 weeks', H2), fig('novelty.png', 150),
      Paragraph('This is called a <b>novelty effect</b>: excitement at the start, then people go back to normal. Customers who pay the fee order at a steady rate from week 1, so the drop is the free group returning to normal.', B),
      Paragraph('Why profit falls even though orders rise', H2), fig('exp_margin.png', 135),
      Paragraph(f'Each extra order is worth about INR {dc["margin_per_order_control"]:.0f} of margin, but free delivery gives up INR {dc["fee_per_order_control"]:.0f} on <b>every</b> order, including the ones that would have happened anyway. The giveaway (INR {-dc["fee_give_away"]:.0f}) is far bigger than the gain (INR {dc["volume_gain"]:.0f}).', B),
      PageBreak()]

nt, l58, l8 = E['novelty_trend'], E['lift_weeks_5_8'], E['lift_week_8']; dbh = Bn['day_behaviour']['table']; fc = Bn['forecast']; bt = Bn['backtest']
S += [Paragraph('Could the result be wrong?', H1), callout('<b>In one line:</b> the test itself is solid; the open questions are about how long and how far we can trust it.'), Spacer(1, 3)]
S += bullets([f'<b>Was the split fair?</b> Yes. Group sizes were 21,098 vs 20,902 (no sign of a broken split), and past ordering and city mix matched. A tiny gap in account age made no difference when adjusted for.',
              '<b>Did free orders hurt the other group?</b> No. On-time rate (80.4% vs 80.3%) and refund rate (2.7% both) are the same in both groups.',
              f'<b>Is the fade real?</b> Yes. The trend across weeks is statistically clear. But any single week is noisy: week 8 alone ({pct(l8["lift"],0)}, range {pct(l8["lo"],0)} to {pct(l8["hi"],0)}) cannot prove the boost is completely gone. Weeks 5 to 8 together show {pct(l58["lift"],0)}.',
              '<b>What the test cannot tell us:</b> what happens after 8 weeks, or with a fee other than INR 25. A habit that only shows up in months 4 to 12 would be invisible.'])
S += [Paragraph('Bonus 1: do night customers also order more by day?', H2),
      Paragraph(f'<b>No.</b> Customers who ordered at night placed {dbh[1]["post_day"]:.2f} day orders in the last 8 weeks versus {dbh[1]["pre_day"]:.2f} before. Everyone else went from {dbh[0]["pre_day"]:.2f} to {dbh[0]["post_day"]:.2f}. The difference ({Bn["day_behaviour"]["did"]:+.2f}, range {Bn["day_behaviour"]["lo"]:+.2f} to {Bn["day_behaviour"]["hi"]:+.2f}) is not meaningful: no daytime boost from night delivery, and no sign it steals daytime orders.', B),
      Paragraph('Bonus 2: night orders for the next 4 weeks (23 Nov to 20 Dec)', H2), fig('forecast.png', 135),
      Paragraph(f'Expect about <b>{fc["weekly"][0]["forecast"]:,.0f} night orders a week</b> (likely range {fc["weekly"][0]["lo80"]:,.0f} to {fc["weekly"][0]["hi80"]:,.0f}), roughly {fc["total_4wk"]:,.0f} in four weeks. Method: the average for each city and weekday over the last four weeks. When tested on weeks it had not seen, the weekly error was {bt["total_weekly_mape_pct"]:.1f}% for the network. It assumes demand stays flat and does not model festive-season changes. If free delivery ends, expect network night orders to drop about 4%.', B),
      Paragraph('Dashboard', H2),
      Paragraph(f'Live dashboard: <b>{a.dashboard_url}</b><br/>Code: <b>{a.repo_url}</b> (folder <font name="Courier">app/</font>). Filters: city, time of day, week, test group. Shows orders, sales (GMV), basket size (AOV), profit per order, repeat rate and on-time %, with a City &gt; Store &gt; Hour drill-down and an "Ask the data" tab (the 12 answers with their queries; free-text questions turn on with an API key). Example check: Hyderabad, night, weeks 9 to 16 shows 5,061 orders and INR -52.1 profit per order, the same as Q7.', B),
      PageBreak()]

S += [Paragraph('How AI was used (AI judgment)', H1), callout('<b>In one line:</b> AI wrote the first drafts quickly; every important number was checked a second way, and one real mistake was caught that way.'), Spacer(1, 4)]
S += [Paragraph('<b>Where AI helped</b>', B)] + bullets(['Reading the nine files and spotting the planted problems (UTC clock, refund rows, the test customer).', 'Writing the first version of the SQL, the experiment statistics, the dashboard and this report.'])
S += [Paragraph('<b>How I checked it</b>', B)] + bullets(['Re-computed all 12 answers in separate pandas code (<font name="Courier">tests/verify_pandas.py</font>). All matched.',
      'Proved the 5 h 30 min shift: duplicate orders from the two systems only line up to the second after the shift.',
      'Checked the dashboard against the SQL answers (Hyderabad night must equal Q7) and that store cost adds up to INR 20,60,800.',
      'Confirmed the experiment three ways (standard test, shuffle test, and a version adjusting for customer differences).'])
S += [Paragraph('<b>One place AI was wrong</b>', B),
      Paragraph('The first draft grouped days into weeks with <font name="Courier">days / 7</font> in SQL. In DuckDB that is decimal division and it rounds, so days 4 to 6 of each week slid into the next week and the last three days became a fake "week 17". The dashboard showed 4,819 Hyderabad night orders instead of 5,061, which exposed it. After fixing it (<font name="Courier">days // 7</font>) the weekly picture changed: the paying group is flat from week 1 and the free group fades to about 0% by week 8. The 12 answers were never affected. A second slip, scaling a scenario by 2 instead of 8 weeks, was caught because the result (6,900 orders) was far from the 29,000 actually seen.', B),
      Paragraph('<b>What is still a model:</b> the policy-scenario table. It assumes customers keep behaving as observed in the test.', B),
      PageBreak()]

S += [Paragraph('Appendix A: the detailed experiment numbers', H1)]
ao, dp, tm = E['aov_night'], E['day_orders_per_user'], E['total_cm_per_user']; bl = E['balance']; srm = E['srm']
rows = [['Measure (night, since launch)', 'Free', 'Control', 'Difference', '95% range', 'p'],
 ['Night orders per customer', f"{o['mean_free']:.4f}", f"{o['mean_control']:.4f}", pct(o['rel_lift']), f"{pct(o['rel_lo'])} to {pct(o['rel_hi'])}", '&lt;0.001'],
 ['Customers with 1+ night order', f"{cv['free']*100:.2f}%", f"{cv['control']*100:.2f}%", f"{cv['diff']*100:+.2f} pp", f"{cv['lo']*100:+.2f} to {cv['hi']*100:+.2f} pp", f"{cv['p']:.2f}"],
 ['Orders per night customer', f"{fq['mean_free']:.2f}", f"{fq['mean_control']:.2f}", pct(fq['rel_lift']), f"{pct(fq['rel_lo'])} to {pct(fq['rel_hi'])}", '&lt;0.001'],
 ['Night basket size (INR)', f"{ao['free']:.1f}", f"{ao['control']:.1f}", f"{ao['diff']:+.1f}", f"{ao['lo']:+.1f} to {ao['hi']:+.1f}", f"{ao['p']:.2f}"],
 ['Profit per night order (INR)', f"{mo['free']:.1f}", f"{mo['control']:.1f}", f"{mo['diff']:+.1f}", f"{mo['lo']:+.1f} to {mo['hi']:+.1f}", '&lt;0.001'],
 ['<b>Profit per customer, night (INR)</b>', f"{mu['mean_free']:.1f}", f"{mu['mean_control']:.1f}", f"<b>{mu['diff']:+.1f}</b>", f"{mu['lo']:+.1f} to {mu['hi']:+.1f}", '&lt;0.001'],
 ['Day orders per customer', f"{dp['mean_free']:.3f}", f"{dp['mean_control']:.3f}", f"{dp['diff']:+.3f}", f"{dp['lo']:+.3f} to {dp['hi']:+.3f}", f"{dp['p']:.2f}"],
 ['Day + night profit per customer', f"{tm['mean_free']:.1f}", f"{tm['mean_control']:.1f}", f"{tm['diff']:+.1f}", f"{tm['lo']:+.1f} to {tm['hi']:+.1f}", f"{tm['p']:.2f}"]]
S += [tbl(rows, [58, 20, 20, 26, 36, 14]), Paragraph('Profit here is variable profit (before the fixed store cost, which is the same in both groups). Ranges for orders per customer use the delta method; basket and profit per order use a customer-level bootstrap. A shuffle (permutation) test and a covariate-adjusted regression give the same answer.', SM),
      Paragraph(f'<b>Fair-split checks:</b> group-size test p = {srm["chi2_p"]:.2f}; past orders per customer {bl["pre_orders"]["free"]:.3f} vs {bl["pre_orders"]["control"]:.3f} (p = {bl["pre_orders"]["p"]:.2f}); city mix p = {bl["city_chi2_p"]:.2f}; account age {bl["tenure_days"]["free"]:.0f} vs {bl["tenure_days"]["control"]:.0f} days (p = {bl["tenure_days"]["p"]:.3f}, tiny). Adjusted lift: {E["adjusted_orders_per_user"]["rel_vs_control_mean"]*100:+.1f}%.', SM),
      Paragraph(f'Weekly lift: weeks 1-2 {pct(E["lift_weeks_1_2"]["lift"],0)}, weeks 3-4 {pct(E["lift_weeks_3_4"]["lift"],0)}, weeks 5-8 {pct(l58["lift"],0)}; trend per week {nt["interaction_coef"]:.4f} orders per customer (p &lt; 0.001).', SM)]
rows = [['Week', ] + [str(int(x)) for x in wk.week], ['Free (orders/customer)'] + [f"{x:.3f}" for x in wk.free], ['Control'] + [f"{x:.3f}" for x in wk.control], ['Lift'] + [pct(x, 0) for x in wk.lift]]
S += [tbl(rows, [36] + [17.2]*8), Paragraph('By city (free vs control lift)', H2)]
rows = [['City', 'Free orders/customer', 'Control', 'Lift', 'Range', 'Profit/customer free', 'Profit/customer control']] + [[r.city, f"{r.free:.3f}", f"{r.control:.3f}", pct(r.lift, 0), f"{pct(r.lo,0)} to {pct(r.hi,0)}", f"{r.cm_user_free:.1f}", f"{r.cm_user_control:.1f}"] for r in city.itertuples()]
S += [tbl(rows, [24, 28, 22, 16, 30, 28, 30]), Paragraph('Policy scenarios (8-week night profit, INR)', H2)]
rows = [['Scenario', 'Night orders', 'Profit before store cost', 'Store cost', 'Night result']] + [[r.scenario.replace('INR25', 'INR 25'), f"{r.night_orders:,.0f}", f"{r.variable_cm:,.0f}", f"{r.store_cost:,.0f}", f"<b>{r.night_contribution:,.0f}</b>"] for r in sc.itertuples()]
S += [tbl(rows, [68, 24, 32, 24, 26]), Paragraph('Model outputs: each customer\'s night ordering rate and profit per order from the free or paying group, applied to all 42,000 customers. "Steady-state" uses weeks 5-8 only.', SM),
      Paragraph('Refund sensitivity', H2),
      Paragraph(f'Night profit per order: {r6.loc["night","cm_headline"]:.1f} (as in brief), {r6.loc["night","cm_refund_at_22pct"]:.1f} if refunds cost 22% of refunded sales, {r6.loc["night","cm_refund_at_100pct"]:.1f} if they cost 100%. Day: {r6.loc["day","cm_headline"]:.1f}, {r6.loc["day","cm_refund_at_22pct"]:.1f}, {r6.loc["day","cm_refund_at_100pct"]:.1f}. The conclusion does not change.', B),
      Paragraph('Assumptions', H2), Paragraph('Night = hour before 4 AM IST (no orders exist from 4 to 6 AM). Launch = 28 Sep 2026; 56 nights x 16 night stores = 896 store-nights. Rider cost uses the order hour in IST. Duplicates resolved by order id, keeping the app row. Refunds attached to the original order\'s period. On time = delivered minutes at most the promised minutes.', B),
      PageBreak(), Paragraph('Appendix B: the query behind each answer', H1)]
for r in ans.itertuples(): S += [Paragraph(f'<b>Q{r.q[1:]}</b>. {plain[r.q]}', B), Preformatted(wrap_sql(r.query), MONO), Spacer(1, 4)]
doc = SimpleDocTemplate('report/Zippto_Night_Owl_Report.pdf', pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=14*mm, bottomMargin=15*mm, title='Zippto Night Owl: report and CFO memo', author='Data Analyst')
doc.build(S, onFirstPage=footer, onLaterPages=footer); print('built')
