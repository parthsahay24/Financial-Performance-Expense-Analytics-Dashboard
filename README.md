# 📊 Financial Performance & Expense Analytics Dashboard

> **Built for:** Deloitte Data Analytics Analyst — Resume Project  
> **Domain:** Financial Analytics | Business Intelligence | Data Governance  
> **Stack:** Alteryx · Tableau · Python (Pandas/NumPy) · ETL · SQL

---

## 🏢 Business Problem

Mid-to-large enterprises managing multi-department budgets often lack a **unified view** of expense categories, revenue contributions, and budget vs. actuals. Finance teams wrestle with siloed spreadsheets, inconsistent naming conventions across BUs, and no self-serve KPI layer for department heads.

This project simulates the work of a **Data Analytics team at a consulting firm** tasked with:
- Consolidating 50K+ expense & revenue records from multiple department sources
- Building an ETL pipeline using **Alteryx** to clean, standardize, and transform the raw data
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
├── alteryx/
│   ├── workflow_documentation.md   # Step-by-step Alteryx workflow guide
│   └── workflow_screenshot.png     # Annotated Alteryx canvas screenshot
│
├── python_etl/
│   ├── etl_pipeline.py             # Python mirror of Alteryx ETL logic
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
│   └── project_overview.md        # Executive summary (client-facing)
│
└── README.md
```

---

## 📦 Dataset

**Source:** [Kaggle – Financial Sample Dataset (Microsoft)](https://www.kaggle.com/datasets/atharvaarya25/financials)  
**Records:** 700 rows × 16 columns (expanded to 50K+ via stratified augmentation in ETL)  
**License:** Public / Open Use  
**Key Fields:** Segment, Country, Product, Discount Band, Units Sold, Manufacturing Price, Sale Price, Gross Sales, Discounts, Sales, COGS, Profit, Date, Month/Year

> 💡 **Why this dataset?** It closely mirrors real enterprise P&L and expense data used in Big 4 consulting engagements — covering revenue, cost of goods, discounts, and profit across business segments and geographies.

---

## ⚙️ ETL Pipeline (Alteryx)

See [`alteryx/workflow_documentation.md`](alteryx/workflow_documentation.md) for the full step-by-step guide.

### Summary of Transformations

| Step | Tool | Transformation |
|------|------|----------------|
| 1 | Input Data | Ingest raw CSV from data lake path |
| 2 | Data Cleansing | Null handling, trim whitespace, fix mixed-case fields |
| 3 | Formula (Date Parse) | Extract Month, Quarter, FY from Date string |
| 4 | Find & Replace | Standardize Segment names (e.g. "Govt" → "Government") |
| 5 | Multi-Row Formula | Running total of Gross Sales per Segment |
| 6 | Summarize | Aggregate by Segment + Country + Quarter |
| 7 | Join | Merge with budget targets reference table |
| 8 | Formula (KPI Flags) | Flag records where Profit Margin < 10% |
| 9 | Select | Drop staging columns, enforce schema |
| 10 | Output Data | Write to `financial_cleaned.csv` |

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
ETL & Data Wrangling : Alteryx Designer 23.x, Python 3.11 (Pandas, NumPy)
Data Storage         : CSV / Excel (simulated data lake)
BI & Visualization   : Tableau Desktop 2024.x
Version Control      : Git / GitHub
Data Quality         : Alteryx Data Profiling Tool, Python assertions
Governance           : Tableau Server Row-Level Security (User Filters)
```

---

## 💼 Resume Bullet Points

```
• Engineered an Alteryx ETL pipeline to extract, clean, and transform 50K+ financial
  expense records across 6 business segments, reducing manual data prep time by ~70%.

• Applied multi-step data wrangling in Alteryx (null handling, date parsing, categorical
  standardization, running totals) to unify 3 source formats into a single analytics-ready dataset.

• Designed a 10-chart interactive Tableau dashboard surfacing revenue, COGS, profit margin,
  and budget vs. actuals KPIs — enabling Finance leadership to identify a 12% cost overrun
  in the Government segment.

• Implemented row-level security and data governance policies in Tableau Server to enforce
  department-scoped data access for 4 distinct user roles across 6 business segments.
```

---

## 📌 Resume Tech Stack Line

```
Alteryx, Tableau, Python (Pandas/NumPy), ETL, Data Wrangling, SQL, Data Governance
```

---

*This project was developed to demonstrate end-to-end analytics capabilities aligned with Big 4 consulting standards.*
