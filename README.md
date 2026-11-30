# Retail Revenue, RFM & Customer Analytics

End-to-end **Data Analyst** portfolio project combining **SQLite SQL analytics** (CTEs, window functions `LAG()` and `DENSE_RANK()`, margin & discount analysis), **Python Pandas ETL & RFM segmentation**, **Scikit-Learn K-Means behavioral clustering** on `Mall_Customers.csv`, and a **live Chart.js executive dashboard**.

- **Live Dashboard:** https://rutvigautami.github.io/Retail-Customer-Analytics/

## Structure

- `sql/analytics_queries.sql` — MoM growth (`LAG`), regional margin breakdown, top products per category (`DENSE_RANK`), discount margin impact
- `src/build_dataset.py` — Builds normalized SQLite `data/retail.db` (`customers`, `orders`, `order_items`)
- `src/analyze_retail.py` — Executes SQL aggregations, quartile RFM scoring, Pareto 80/20 concentration, K-Means (`K=5`) clustering, saves charts (`reports/`) & JSON (`docs/summary.json`)
- `docs/index.html` — Interactive executive KPI dashboard reading `docs/summary.json`

## Run Locally

```bash
pip install pandas numpy matplotlib seaborn scikit-learn
python src/build_dataset.py
python src/analyze_retail.py
```
