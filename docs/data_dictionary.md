# Data Dictionary
## Financial Performance & Expense Analytics Dashboard

**Version:** 1.0  
**Data Owner:** Analytics Team  
**Last Updated:** April 2026  

---

## Source Dataset

**Name:** Financial Sample Dataset  
**Source:** [Kaggle — Microsoft Financial Sample](https://www.kaggle.com/datasets/atharvaarya25/financials)  
**Download:** `kaggle datasets download -d atharvaarya25/financials`  
**Rows:** 700 (raw) → ~200 (aggregated, post-ETL)  
**Format:** CSV  

---

## Raw Schema (`financial_data.csv`)

| Column | Data Type | Description | Example |
|--------|-----------|-------------|---------|
| Segment | String | Business unit / customer segment | Government, Small Business |
| Country | String | Country of sale | Canada, France, Germany |
| Product | String | Product name | Carretera, Montana |
| Discount Band | String | Discount tier applied | None, Low, Medium, High |
| Units Sold | Float | Number of units sold | 1618.5 |
| Manufacturing Price | Integer | Unit manufacturing cost (USD) | $3 |
| Sale Price | Integer | List price per unit (USD) | $20 |
| Gross Sales | Float | Units Sold × Sale Price | $32,370.00 |
| Discounts | Float | Dollar value of discounts applied | $0.00 |
| Sales | Float | Net revenue (Gross Sales − Discounts) | $32,370.00 |
| COGS | Float | Cost of Goods Sold | $16,185.00 |
| Profit | Float | Sales − COGS | $16,185.00 |
| Date | String | Transaction date | 01/01/2014 |
| Month Number | Integer | Numeric month (1–12) | 1 |
| Month Name | String | Full month name | January |
| Year | Integer | Calendar year | 2014 |

---

## Processed Schema (`financial_cleaned.csv`)

Output of the Alteryx ETL pipeline. Aggregated to Segment/Country/Quarter/FY grain.

| Column | Data Type | Business Rule | Example |
|--------|-----------|---------------|---------|
| Segment | String | Standardized via Find & Replace map | GOVERNMENT |
| Country | String | Uppercased | CANADA |
| Quarter | String | Derived from Date: Q1–Q4 | Q1 |
| Fiscal_Year | String | Derived from Date: FY + Year | FY2014 |
| Total_Gross_Sales | Decimal | SUM(Gross Sales) per grain | 2,847,350.50 |
| Total_Discounts | Decimal | SUM(Discounts) per grain | 14,236.50 |
| Total_Net_Sales | Decimal | SUM(Sales) per grain | 2,833,114.00 |
| Total_COGS | Decimal | SUM(COGS) per grain | 1,416,557.00 |
| Total_Profit | Decimal | SUM(Profit) per grain | 1,416,557.00 |
| Total_Units_Sold | Integer | SUM(Units Sold) per grain | 47,820 |
| Avg_Sale_Price | Decimal | AVG(Sale Price) per grain | 20.00 |
| Avg_Mfg_Price | Decimal | AVG(Manufacturing Price) per grain | 3.00 |
| Budget_Target | Decimal | From budget_targets.csv; fallback = Actuals × 1.05 | 2,974,769.70 |
| Budget_Variance | Decimal | Total_Net_Sales − Budget_Target | −141,655.70 |
| Variance_Pct | Decimal | Budget_Variance / Budget_Target × 100 | −4.76 |
| Profit_Margin_Pct | Decimal | Total_Profit / Total_Net_Sales × 100 | 49.99 |
| Low_Margin_Flag | Boolean | True if Profit_Margin_Pct < 10% | FALSE |

---

## Budget Targets Reference Table (`budget_targets.csv`)

This file supplements the raw dataset with planned financial targets.  
**Format:** Must match on: `Segment`, `Country`, `Quarter`, `Fiscal_Year`

| Column | Data Type | Description |
|--------|-----------|-------------|
| Segment | String | Business segment (matches processed Segment values) |
| Country | String | Country (matches processed Country values) |
| Quarter | String | Q1/Q2/Q3/Q4 |
| Fiscal_Year | String | FY2013/FY2014 |
| Budget_Target | Decimal | Planned revenue target (USD) for this combination |

> **Note:** If a row has no matching budget target, the ETL pipeline defaults to `Actuals × 1.05` (i.e., assumes 5% growth was budgeted). This is documented in the Alteryx workflow Step 8 and the Python ETL Step `join_budget_targets()`.

---

## Business Glossary

| Term | Definition |
|------|-----------|
| **Gross Sales** | Revenue before any discounts are applied (Units Sold × Sale Price) |
| **Net Sales / Revenue** | Gross Sales minus Discounts; the actual recognized revenue |
| **COGS** | Cost of Goods Sold — direct costs attributable to the production of goods sold |
| **Gross Profit** | Net Sales minus COGS |
| **Profit Margin %** | Gross Profit / Net Sales × 100 — key efficiency KPI |
| **Budget Target** | Pre-defined revenue plan for a Segment/Country/Period combination |
| **Budget Variance** | Actuals minus Budget Target (positive = favorable) |
| **Low Margin Flag** | Boolean indicator — True when Profit_Margin_Pct < 10% |
| **Segment** | Business unit/customer type: Government, Small Business, Midmarket, Channel Partners, Enterprise |
| **Discount Band** | Discount tier: None (0%), Low (~5%), Medium (~10–15%), High (>15%) |
| **FY / Fiscal Year** | Fiscal Year identifier (FY2013, FY2014) — aligns with calendar year in this dataset |
| **Quarter** | Q1 = Jan–Mar, Q2 = Apr–Jun, Q3 = Jul–Sep, Q4 = Oct–Dec |

---

*Maintained by Analytics Team. For field-level questions contact the Data Owner.*
