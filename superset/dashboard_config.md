# Apache Superset — Dashboard Configuration

> **Dashboard:** Financial Performance & Expense Analytics  
> **Data Source:** `data/processed/financial_merged.csv` (loaded into PostgreSQL / SQLite)  
> **Refresh Cadence:** On-demand or scheduled via Superset's SQL Lab

---

## Data Connection

1. **Database:** The merged financial dataset (`financial_merged.csv`, output of `api_integration.py`) is loaded into a SQL-compatible database (PostgreSQL recommended; SQLite for local dev).
2. **Dataset Registration:** A Superset dataset is registered pointing to the `financial_merged` table, exposing all 16 fields (Segment, Country, Product, Discount Band, Units Sold, Manufacturing Price, Sale Price, Gross Sales, Discounts, Sales, COGS, Profit, Date, Month, Quarter, FY).
3. **Metrics:** Calculated metrics are defined at the dataset level — `SUM(Sales)`, `SUM(Profit)`, `SUM(COGS)`, `AVG(Profit) / AVG(Sales) AS profit_margin_pct`.

---

## Chart Configuration

| Chart Name | Chart Type | Metric | Dimensions / Filters |
|---|---|---|---|
| Total Revenue (YTD) | KPI Card (Big Number) | `SUM(Sales)` | Year filter |
| Total COGS | KPI Card (Big Number) | `SUM(COGS)` | Year, Country |
| Gross Profit Margin % | KPI Card (Big Number with Trendline) | `SUM(Profit) / SUM(Sales) * 100` | Segment |
| Revenue by Segment | Bar Chart | `SUM(Sales)` | Segment (x-axis), Year filter |
| Monthly Expense Trend | Line Chart | `SUM(COGS)` | Month (x-axis), Segment & Country filters |
| Top 10 Products by Profit | Horizontal Bar Chart | `SUM(Profit)` | Product (y-axis), `LIMIT 10`, Segment filter |
| Budget vs. Actuals Variance | Grouped Bar Chart | `SUM(Sales)` vs `SUM(Budget_Target)` | Quarter (x-axis) |
| Discount Impact Analysis | Scatter Plot | `SUM(Discounts)` vs `SUM(Profit)` | Discount Band color encoding |

### Dashboard Layout

- **Top row:** Three KPI cards (Total Revenue, Total COGS, Gross Profit Margin %)
- **Middle row:** Revenue by Segment bar chart + Monthly Expense Trend line chart
- **Bottom row:** Top 10 Products bar chart + Discount Impact scatter plot
- **Global filters:** Year, Segment, Country (applied via Superset's native filter bar)

---

## Row-Level Security (RLS)

Apache Superset's built-in **Row-Level Security** feature is configured to restrict financial data access based on the `Segment` field.

### RLS Rules

| Rule Name | Role | Clause | Effect |
|---|---|---|---|
| `rls_segment_government` | `segment_manager_government` | `Segment = 'Government'` | User sees only Government rows |
| `rls_segment_midmarket` | `segment_manager_midmarket` | `Segment = 'Midmarket'` | User sees only Midmarket rows |
| `rls_segment_enterprise` | `segment_manager_enterprise` | `Segment = 'Enterprise'` | User sees only Enterprise rows |
| `rls_segment_smallbiz` | `segment_manager_smallbusiness` | `Segment = 'Small Business'` | User sees only Small Business rows |
| `rls_segment_channel` | `segment_manager_channelpartners` | `Segment = 'Channel Partners'` | User sees only Channel Partners rows |
| *(no rule)* | `finance_admin` | *(unrestricted)* | Full access to all segments |

### Setup Steps

1. **Security → Row Level Security** in the Superset admin panel.
2. Create one rule per segment, mapping the Superset role to a `WHERE` clause filter on the `Segment` column.
3. Assign users to the appropriate role (`segment_manager_*` or `finance_admin`).
4. When a restricted user opens the dashboard, Superset automatically appends the RLS clause to every query, ensuring they only see rows matching their segment.

---

## Notes

- Superset connects to the same cleaned dataset produced by the Python ETL pipeline (`etl_pipeline.py`) and the REST API integration (`api_integration.py`).
- For production deployments, the CSV is loaded into PostgreSQL via `COPY` or `pandas.to_sql()` for optimal query performance.
- Dashboard JSON exports can be version-controlled alongside this config file.
