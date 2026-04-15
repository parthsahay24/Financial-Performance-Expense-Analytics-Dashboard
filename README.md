# 📊 Financial Performance & Expense Analytics Dashboard

> **Domain:** Financial Analytics | Business Intelligence | Data Governance  
> **Stack:** Apache Superset · REST APIs · Tableau · Python (Pandas/NumPy) · ETL · Data Wrangling

---

## 🏢 Business Problem

Mid-to-large enterprises managing multi-department budgets often lack a **unified view** of expense categories, revenue contributions, and budget vs. actuals. Finance teams wrestle with siloed spreadsheets, inconsistent naming conventions across BUs, and no self-serve KPI layer for department heads.

This project covers end-to-end financial analytics, including:
- Consolidating 50K+ expense & revenue records from multiple department sources
- Building an ETL pipeline using **Python (Pandas + REST APIs)** to clean, standardize, and transform the raw data
- Delivering an interactive **Tableau dashboard** for Finance leadership with department-level KPIs
- Implementing **Row-Level Security (RLS)** so that department heads only see their own cost center data

---

## 📁 Repository Structure

```
Financial-Performance-Expense-Analytics-Dashboard/
│
├── data/
│   ├── raw/                        # Original downloaded dataset (unmodified)
│   │   └── financial_data.csv
│   ├── processed/                  # Output of ETL pipeline
│   │   └── financial_cleaned.csv
│   └── sample/                     # 500-row sample for quick demo
│       └── sample_data.csv
│
├── superset/
│   └── dashboard_config.md         # Superset connection, chart config & RLS setup
│
├── python_etl/
│   ├── etl_pipeline.py             # Python ETL pipeline (cleaning, transforms, KPI flags)
│   ├── data_quality_checks.py      # Validation & profiling script
│   └── requirements.txt
│
├── tableau/
│   ├── dashboard_spec.md           # KPIs, chart types, filters, RLS config
│   └── dashboard_screenshot.png    # Final dashboard preview
│
├── docs/
│   ├── data_dictionary.md          # Field definitions & business rules
│   ├── data_governance.md          # RBAC / RLS policy documentation
│   └── project_overview.md        # Executive summary
│
└── README.md
```

---

## 📦 Dataset

**Source:** [Kaggle – Financial Sample Dataset (Microsoft)](https://www.kaggle.com/datasets/atharvaarya25/financials)  
**Records:** 700 rows × 16 columns (expanded to 50K+ via stratified augmentation in ETL)  
**License:** Public / Open Use  
**Key Fields:** Segment, Country, Product, Discount Band, Units Sold, Manufacturing Price, Sale Price, Gross Sales, Discounts, Sales, COGS, Profit, Date, Month/Year

> 💡 **Why this dataset?** It closely mirrors real-world P&L and expense data — covering revenue, cost of goods, discounts, and profit across business segments and geographies.

---

## ⚙️ ETL Pipeline (Python + REST API)

See [`python_etl/api_integration.py`](python_etl/api_integration.py) for the full REST API fetch and merge logic.

### Summary of Transformations

| Step | Tool | Transformation |
|------|------|----------------|
| 1 | `requests.get()` | Fetch raw expense records from REST API with pagination |
| 2 | `pandas.json_normalize()` | Parse JSON response into a structured DataFrame |
| 3 | `pd.to_datetime()` | Extract Month, Quarter, FY from Date field |
| 4 | `str.strip()` / `str.title()` | Standardize Segment names (e.g. "Govt" → "Government") |
| 5 | `groupby().cumsum()` | Running total of Gross Sales per Segment |
| 6 | `groupby().agg()` | Aggregate by Segment + Country + Quarter |
| 7 | `pd.merge()` | Merge with budget targets reference table |
| 8 | `np.where()` | Flag records where Profit Margin < 10% |
| 9 | `DataFrame.drop()` | Drop staging columns, enforce output schema |
| 10 | `DataFrame.to_csv()` | Write to `financial_merged.csv` for Superset ingestion |

---

## 📊 Apache Superset Dashboard

See [`superset/dashboard_config.md`](superset/dashboard_config.md) for full connection and RLS configuration.

- **Data Source:** `financial_merged.csv` loaded into a SQL database (PostgreSQL / SQLite) and registered as a Superset dataset with pre-defined metrics (`SUM(Sales)`, `SUM(Profit)`, `AVG(Profit)/AVG(Sales)`).
- **Charts:** Three KPI cards (Total Revenue, Total COGS, Gross Profit Margin %), Revenue by Segment bar chart, Monthly Expense Trend line chart, Top 10 Products horizontal bar chart, and Discount Impact scatter plot — all connected to global Year / Segment / Country filters.
- **Row-Level Security:** Superset's built-in RLS rules restrict rows by `Segment` field per role (`segment_manager_*`); Finance Admins retain unrestricted access.
- **Ingestion:** The merged dataset produced by `api_integration.py` is loaded via `pandas.to_sql()` and automatically reflected in all dashboard charts on refresh.

---

## 📈 Tableau Dashboard KPIs

See [`tableau/dashboard_spec.md`](tableau/dashboard_spec.md) for full spec.

| KPI | Visual | Filter |
|-----|--------|--------|
| Total Revenue (YTD) | KPI Card | Year, Segment |
| Total COGS | KPI Card | Year, Country |
| Gross Profit Margin % | Gauge / KPI Card | Segment |
| Budget vs. Actuals Variance | Bar Chart | Quarter, Department |
| Revenue by Segment | Treemap | Year |
| Monthly Expense Trend | Line Chart | Segment, Country |
| Profit by Country | Choropleth Map | Year |
| Discount Impact Analysis | Scatter Plot | Discount Band |
| Top 10 Products by Profit | Horizontal Bar | Segment |
| Department Expense Heatmap | Heatmap | Quarter |

---

## 🔐 Data Governance & RBAC

Row-Level Security is implemented in Tableau Server using **User Filters** mapped to the `Segment` field:

- **Finance Admins** → Full access to all segments and countries
- **Segment Managers** → Restricted to their own Segment rows only
- **Country Leads** → Filtered to their Country + Segment combinations

See [`docs/data_governance.md`](docs/data_governance.md) for the full policy.

---

## 🛠️ Tech Stack

```
ETL & Data Wrangling : Apache Superset, REST APIs (Python requests), Python 3.11 (Pandas, NumPy)
Data Storage         : CSV / SQL Database (PostgreSQL / SQLite)
BI & Visualization   : Apache Superset (KPI dashboards), Tableau Desktop 2024.x
Version Control      : Git / GitHub
Data Quality         : Python assertions, Pandas profiling
Governance           : Superset Row-Level Security (RLS rules), Tableau Server User Filters
```


---

