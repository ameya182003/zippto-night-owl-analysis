# Zippto Night Owl: are late-night orders making or losing money?

India AI Open, Round 2, Data Analyst (Gen AI), Build.

**Answer in one line:** night orders lose about INR 21.5 each (INR -6.3 lakh over 8 weeks); free night delivery adds +14.9% orders but cuts margin per user by INR 12.5 and its lift fades to about zero by week 8. Recommendation in `report/CFO_memo.md` (page 1 of the report).

## Deliverables
| Brief item | Where |
|---|---|
| Report + CFO memo (M6) | `report/Zippto_Night_Owl_Report.pdf` (memo is page 1) |
| M1 data quality | report section 2, `sql/01_clean.sql`, `sql/02_data_quality.sql` |
| M2 unit economics | report section 3, `sql/05_unit_economics.sql` |
| M3 the 12 answers + queries | report section 1 + Appendix A, `sql/03_answers.sql`, `outputs/answer_table.csv` |
| M4 experiment | report section 4, `sql/04_experiment.sql`, `analysis/experiment_stats.py` |
| M5 dashboard | `app/streamlit_app.py` (deploy steps below) |
| M7 AI judgment | report section 8 |
| Bonus | report section 7 (`analysis/bonus.py`): day behaviour of night users, 4-week forecast |

## Reproduce
```bash
pip install -r requirements.txt
# put the unzipped dataset files in data/ (orders.csv is git-ignored; download from the brief link)
python build.py                       # SQL pipeline, answers, dashboard data
python analysis/experiment_stats.py
python analysis/bonus.py
python analysis/make_charts.py
python report/build_report.py --dashboard-url <URL> --repo-url <URL>
python tests/verify_pandas.py         # independent pandas check of the answers
streamlit run app/streamlit_app.py
```

## Deploy the dashboard (Streamlit Community Cloud, free, no login to view)
1. Push this repo to a **public** GitHub repo.
2. share.streamlit.io -> New app -> pick the repo, main file `app/streamlit_app.py`.
3. Open the URL in an incognito window and test the filters, then paste it into the submission form.
`app/dashboard_data.parquet` and `app/exp_users.parquet` (about 6 MB) are committed so the app needs no raw data.

## Key cleaning decisions
- 3,702 duplicate rows (same `order_id` from app and legacy POS): keep one, prefer the app row.
- `legacy_pos` timestamps are UTC (102,224 rows): +5:30 to IST. Otherwise 15,484 orders flip between night and day.
- City from `store_id` -> `stores.city` (13 spellings -> 4).
- Refunds (`-R` rows) linked to the original order; 900 test orders and cancelled orders excluded.
