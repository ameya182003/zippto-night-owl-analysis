# Zippto Night Owl: are late-night orders making or losing money?

India AI Open, Round 2 · Data Analyst (Gen AI) · Build

**Answer: they lose money as run today.** Each night order loses INR 21.5 (a day order earns INR 97), which is INR -6.3 lakh over 8 weeks. Free delivery adds orders but loses profit.

| Deliverable | Link |
|---|---|
| Live dashboard | https://zippto-night-owl-am.streamlit.app/ |
| Report with CFO memo (PDF) | [report/Zippto_Night_Owl_Report.pdf](report/Zippto_Night_Owl_Report.pdf) |
| Answers and queries | [ANSWERS.md](ANSWERS.md), [sql/](sql/) |

If the dashboard shows a sleep screen, click the wake-up button and wait a minute or two.

## The problem

Zippto, a 10-minute grocery app, launched midnight-to-4 AM delivery in 4 cities and waived the delivery fee for a random half of its users. This project asks whether night delivery makes money, whether free delivery works, and what to do next. The data covers 16 weeks (8 before launch, 8 after).

## Key results

- **Break-even:** about 47 night orders per store per night; actual 33.
- **City margin per night order (INR):** Bengaluru -1.8, Mumbai -9.4, Gurugram -50.7, Hyderabad -52.1.
- **Free delivery:** +14.9% night orders per customer (95% CI +10.1% to +19.8%), INR -12.5 profit per customer. Weekly lift fell from +37% to about 0%.
- **Daytime effect:** no meaningful change in day orders among night customers.
- **Forecast:** about 3,570 night orders a week for the next 4 weeks.
- **Recommendation:** charge INR 25 to everyone; trial night delivery only in Bengaluru and Mumbai (modelled, not observed).

## Tech stack

| Area | Used |
|---|---|
| Language | Python, SQL |
| Data cleaning and analysis | DuckDB, pandas, NumPy |
| Statistics | SciPy, statsmodels |
| Charts | Plotly (dashboard), Matplotlib (report) |
| Dashboard | Streamlit, hosted on Streamlit Community Cloud |
| Ask the data | Google Gemini API (text-to-SQL), DuckDB |
| Report | ReportLab |
| Data files | CSV, Parquet (PyArrow) |
| Automation | GitHub Actions, Playwright (keeps the app awake) |

## Project flow

```
data/*.csv
  -> sql/            load, clean, answer, experiment, unit economics (DuckDB)
  -> build.py        runs the SQL, writes outputs/ and the dashboard data
  -> analysis/       experiment statistics, bonus analysis, charts
  -> report/         PDF report with the CFO memo
  -> app/            Streamlit dashboard
```

## Repository layout

| Path | Contents |
|---|---|
| `sql/00_load.sql` to `05_unit_economics.sql` | All queries |
| `build.py`, `run_answers.py`, `run_sql.py` | Run the SQL |
| `analysis/` | `experiment_stats.py`, `bonus.py`, `make_charts.py` |
| `app/` | `streamlit_app.py`, `ask_data.py`, dashboard data, `answers.csv` |
| `outputs/` | Data quality, unit economics, answers, experiment and forecast results |
| `report/` | `build_report.py`, figures, CFO memo, PDF |
| `tests/` | `verify_pandas.py`, `test_ask_data.py` |
| `.github/workflows/keep-awake.yml` | Scheduled visit to the live app |

## Where each requirement is

| Requirement | Report | Code and outputs |
|---|---|---|
| M1 Data quality | p.2 | `sql/01_clean.sql`, `sql/02_data_quality.sql`, `outputs/DQ*.csv` |
| M2 Unit economics | p.3 | `sql/05_unit_economics.sql`, `outputs/UE*.csv` |
| M3 12 questions | p.2, p.8 | `sql/03_answers.sql`, `outputs/answer_table.csv` |
| M4 Experiment | p.4-5, p.7 | `sql/04_experiment.sql`, `analysis/experiment_stats.py` |
| M5 Dashboard | p.5 | `app/streamlit_app.py` |
| M6 CFO memo | p.1 | `report/build_report.py`, `report/CFO_memo.md` |
| M7 AI judgment | p.6 | this file, below |
| Bonus | p.5, dashboard | `analysis/bonus.py`, `app/ask_data.py` |

## Data cleaning

340,249 raw rows to 316,981 delivered orders.

| Issue | Rows | Fix |
|---|---|---|
| Duplicate rows (app and old POS) | 3,702 | One row per order_id, app row preferred |
| City spellings (13 for 4 cities) | 102,359 | City taken from the store table |
| UTC mixed with IST | 102,224 | Add 5 h 30 min |
| Refunds stored as separate rows | 10,128 | Attached to the original order |
| Test orders | 917 | Removed |
| Cancelled orders | 8,691 | Out of scope |

## Definitions

- **Night:** 00:00 to 03:59 IST. **Since launch:** from 28 Sep 2026.
- **Net revenue:** 22% x (GMV - discount) + delivery fee.
- **Contribution margin:** net revenue - rider cost - packaging (INR 7) - night store cost.
- **Night store cost:** INR 2,300 per store per night, 16 stores, 56 nights, including nights with no orders.

## Experiment method

42,000 customers were randomly split: 21,098 free delivery, 20,902 control. The analysis checks the split (group size, past orders, city mix, account age), then measures conversion, frequency, basket size and margin with confidence intervals. It is confirmed with a permutation test and a covariate-adjusted regression, and checked week by week for a novelty effect.

## Dashboard

- Filters: city, hour band, week, experiment group.
- Measures: orders, GMV, AOV, margin per order, repeat rate, on-time %.
- Tabs: Trend, Unit economics, Drill-down (City, Store, Hour), Experiment, Ask the data, About the data.

## Ask the data

- **12 business questions:** calculated in advance and shown with their SQL queries. No AI call is made.
- **Typed questions:** any question the order data can answer. Gemini writes the SQL (text-to-SQL, not RAG), DuckDB runs it, and Gemini explains the result. The SQL is shown to the user.

Guards:

- Off-topic questions (chit-chat, general knowledge) are refused.
- Requests for API keys, passwords, instructions or rule overrides are refused before any AI call.
- Only a single read-only SELECT is run, with file and network access disabled.
- Each session is limited to 15 typed questions.

## Run it

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/streamlit_app.py
```

For typed questions, copy `.env.example` to `.env` and set `GEMINI_API_KEY` (on Streamlit Cloud, use Secrets). Never commit the key.

To rebuild from raw data, put `orders.csv` in `data/` (not committed because of its size), then:

```bash
python build.py
python analysis/experiment_stats.py
python analysis/bonus.py
python analysis/make_charts.py
python report/build_report.py --dashboard-url https://zippto-night-owl-am.streamlit.app/ --repo-url https://github.com/ameya182003/zippto-night-owl-analysis
python tests/verify_pandas.py
python tests/test_ask_data.py
```

## AI use

AI tools wrote first drafts of the SQL, statistics, dashboard and report. Checks: a second pandas implementation, dashboard totals against SQL, and three methods for the experiment. Mistakes caught:

- `days / 7` in DuckDB gave wrong week numbers; fixed with `days // 7`.
- The Ask tab returned only an hour with no values, and explained only the first 30 result rows; both fixed.
- Its first SQL filter did not stop queries from reading local files; external access is now disabled.

## Limits

- Only 8 weeks of night data; long-term habit effects cannot be measured.
- Policy scenarios are models, not observed results.
- The forecast is flat and ignores festivals.
- If store cost is shared with daytime work, the night loss is somewhat overstated.
