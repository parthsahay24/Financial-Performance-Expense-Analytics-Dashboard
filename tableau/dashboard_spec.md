# Tableau Dashboard Specification
## Financial Performance & Expense Analytics Dashboard

**Tool:** Tableau Desktop 2024.x  
**Data Source:** `data/processed/financial_cleaned.csv`  
**Dashboard Target:** Finance Leadership + Department Managers  
**Published To:** Tableau Server (with Row-Level Security)  

---

## Dashboard Architecture

The final deliverable consists of **3 dashboard sheets** connected via filter actions:

| Sheet | Name | Audience |
|-------|------|----------|
| 1 | Executive Summary | C-Suite / Finance Director |
| 2 | Segment Deep Dive | Segment Managers |
| 3 | Country & Budget Analysis | Country Leads / FP&A |

---

## Sheet 1: Executive Summary Dashboard

### KPI Cards (top row — 4 across)

Build these as single-value worksheets, then tile into the dashboard.

**KPI 1 — Total Revenue (YTD)**
- Measure: `SUM([Total_Net_Sales])`
- Format: `$#,##0.0M`
- Color: Electric Blue (`#1E90FF`)
- Comparison: vs. prior year (LOD expression below)

```tableau
// YoY Revenue Change %
(SUM([Total_Net_Sales]) - 
  {FIXED [Fiscal_Year]: SUM([Total_Net_Sales])}) /
  {FIXED [Fiscal_Year]: SUM([Total_Net_Sales])} * 100
```

**KPI 2 — Total COGS**
- Measure: `SUM([Total_COGS])`
- Format: `$#,##0.0M`
- Color: Amber (`#FFA500`)

**KPI 3 — Gross Profit Margin %**
- Calculated Field:
```tableau
SUM([Total_Profit]) / SUM([Total_Net_Sales]) * 100
```
- Format: `0.0%`
- Color: Conditional: Green if > 15%, Red if < 10%

**KPI 4 — Budget Variance (Total)**
- Measure: `SUM([Budget_Variance])`
- Format: `$#,##0.0M` with +/- sign
- Color: Green if positive, Red if negative

---

### Chart 1: Revenue by Segment (Treemap)

**Type:** Treemap  
**Dimensions:**
- Color: `Segment`
- Size: `SUM([Total_Net_Sales])`
- Label: `Segment`, `SUM([Total_Net_Sales])` (formatted as $M)

**Color palette:** Custom 6-color palette — one per segment  
**Tooltip:** Segment, Revenue, Profit Margin %, Units Sold  
**Filter:** Fiscal Year (global filter)  

---

### Chart 2: Monthly Revenue & COGS Trend (Dual-Axis Line)

**Type:** Dual-axis line chart  
**X-axis:** Fiscal_Year + Quarter (combined date field)  
**Y-axis 1 (Left):** `SUM([Total_Net_Sales])` — Blue line, filled area  
**Y-axis 2 (Right):** `SUM([Total_COGS])` — Orange dashed line  

**Calculated field for X-axis date ordering:**
```tableau
// Period Sort Key
IF [Fiscal_Year] = "FY2013" AND [Quarter] = "Q1" THEN 1
ELSEIF [Fiscal_Year] = "FY2013" AND [Quarter] = "Q2" THEN 2
// ... (or use row_number approach)
END
```

**Better approach — create a combined Period field:**
```tableau
[Fiscal_Year] + " " + [Quarter]
// Then sort by MIN(Date) within each period
```

**Mark annotations:** Add a reference line at break-even (COGS = Revenue)

---

### Chart 3: Profit by Country (Choropleth Map)

**Type:** Filled Map  
**Geographic field:** `Country` (assign role: Country/Region)  
**Color:** `SUM([Total_Profit])` — sequential color scale  
- Min: Light grey  
- Max: Deep emerald green  
- Diverging at 0 (negative profit = red gradient)  

**Tooltip:** Country, Revenue, COGS, Profit, Margin %  
**Filter:** Fiscal Year  

---

## Sheet 2: Segment Deep Dive Dashboard

### Chart 4: Budget vs. Actuals by Quarter (Grouped Bar)

**Type:** Grouped Bar Chart  
**X-axis:** Quarter  
**Y-axis:** Sales amount  
**Color:** Two-measure groups:
- `Total_Net_Sales` — Blue (`#2563EB`)
- `Budget_Target` — Light Grey (`#CBD5E1`)

**Variance annotation layer:** Add a line chart overlay:
- `Budget_Variance` on secondary axis (line, orange)
- Reference line at 0  

**Build using Measure Names / Measure Values:**
1. Drag `Measure Names` to Color
2. Filter Measure Names to: `Total_Net_Sales`, `Budget_Target`
3. Drag `Measure Values` to Rows
4. Add `Budget_Variance` as secondary axis (line mark)

**Filter:** Segment (Parameter-driven, connected to Sheet 1 filter action)

---

### Chart 5: Department Expense Heatmap

**Type:** Heatmap  
**Rows:** `Segment`  
**Columns:** `Quarter`  
**Color:** `SUM([Total_COGS])` — sequential blue scale  
**Size:** Fixed (square marks)  
**Label:** `SUM([Total_COGS])` formatted as `$#,##0K`  

Add a second heatmap view for `Profit_Margin_Pct` using a diverging Red-Grey-Green color scale.

---

### Chart 6: Top 10 Products by Profit (Horizontal Bar)

**Type:** Horizontal Bar  
**Dimension:** `Segment` (or if using raw data: `Product`)  
**Measure:** `SUM([Total_Profit])`  
**Sort:** Descending by profit  
**Limit:** Top 10 (use a Rank calculation):

```tableau
// Rank by Profit
RANK(SUM([Total_Profit]))
```

Then filter to Rank ≤ 10.

**Color:** Profit Margin % on a green-to-red diverging scale  
**Reference Line:** Average profit across all segments  

---

## Sheet 3: Country & Budget Analysis Dashboard

### Chart 7: Discount Impact Scatter Plot

**Type:** Scatter Plot  
**X-axis:** `AVG([Total_Discounts])`  
**Y-axis:** `AVG([Profit_Margin_Pct])`  
**Color:** `Segment`  
**Size:** `SUM([Total_Units_Sold])`  
**Shape:** Circle  

**Add trend line:** Linear regression (Tableau built-in)  
- Show confidence bands  
- Show R² in tooltip  

**Insight to surface:** Segments with high discounts and low margin (High Discount Band + Low_Margin_Flag = True) should appear in the bottom-right quadrant.

---

### Chart 8: Variance % by Segment & Country (Text Table / Crosstab)

**Type:** Crosstab  
**Rows:** `Segment`  
**Columns:** `Country`  
**Values:** `AVG([Variance_Pct])` formatted as `+0.0%;-0.0%`  
**Color encoding:** 
- Green: Variance > 5% (over budget target = exceeded)
- Red: Variance < -5% (under budget)
- White: Within ±5%

**Tooltip:** Segment, Country, Actuals, Budget Target, Variance $, Variance %

---

## Calculated Fields Summary

Create these in Tableau before building charts:

```tableau
// 1. Overall Profit Margin %
[Profit Margin %] = SUM([Total_Profit]) / SUM([Total_Net_Sales]) * 100

// 2. Revenue vs Prior Year (requires Fiscal_Year parameter or table calc)
[YoY Revenue Change] = 
  (SUM([Total_Net_Sales]) - LOOKUP(SUM([Total_Net_Sales]), -4)) /
  ABS(LOOKUP(SUM([Total_Net_Sales]), -4)) * 100
// Note: -4 periods assumes quarterly data, going back 4 quarters = 1 year

// 3. COGS Ratio
[COGS Ratio] = SUM([Total_COGS]) / SUM([Total_Net_Sales]) * 100

// 4. Margin Category (for color encoding)
[Margin Category] = 
  IF [Profit Margin %] >= 20 THEN "High (≥20%)"
  ELSEIF [Profit Margin %] >= 10 THEN "Medium (10–20%)"
  ELSE "Low (<10%)"
  END

// 5. Variance Status
[Variance Status] =
  IF [Budget_Variance] > 0 THEN "Over Target ▲"
  ELSEIF [Budget_Variance] < 0 THEN "Under Target ▼"
  ELSE "On Target"
  END
```

---

## Filters & Parameters

### Global Filters (apply to all sheets via context filter)
- **Fiscal Year** — Single select dropdown, default: most recent year
- **Segment** — Multi-select, default: All
- **Country** — Multi-select, default: All

### Dashboard Actions
1. **Filter Action:** Click on Treemap segment → filters all other charts to that segment
2. **Highlight Action:** Hover on heatmap cell → highlights matching bars in Budget vs. Actuals chart
3. **URL Action:** (Optional) Link segment name to an external drill-down report

---

## Formatting & Design Standards

### Color Palette
```
Primary Blue:     #2563EB
Success Green:    #16A34A
Warning Amber:    #D97706
Danger Red:       #DC2626
Neutral Grey:     #6B7280
Background:       #F8FAFC
Card Background:  #FFFFFF
Border:           #E2E8F0
```

### Typography
- Dashboard Title: 20pt Bold, Dark Grey `#1E293B`
- Section Headers: 14pt Bold
- KPI Values: 28pt Bold (with color by status)
- Chart Titles: 12pt Bold
- Axis Labels: 10pt Regular
- Source note: 9pt Italic, Grey

### Layout
- Dashboard size: Fixed 1400px × 900px (optimized for 1080p monitor)
- Padding: 12px between all containers
- KPI cards: Row of 4 across top (25% width each), height 120px
- Map: Right panel, 40% width
- Trend line: Bottom 40%, full width

---

## Row-Level Security Configuration

See `docs/data_governance.md` for the full RBAC setup.

**Quick Reference — Tableau Server User Filter:**

1. In Tableau Desktop: **Server** → **Create User Filter** → Select `Segment` field
2. Assign each Tableau Server user to their permitted Segment values
3. Save filter as a hidden field: `[User_Segment_Filter]`
4. Apply as Data Source Filter (not just view filter — prevents data extraction bypass)
5. Publish to Tableau Server with **Embed Credentials: OFF**

**User-to-Segment Mapping Table (example):**

| Tableau User | Permitted Segments |
|-------------|-------------------|
| finance.admin@company.com | ALL |
| gov.manager@company.com | Government |
| smb.manager@company.com | Small Business |
| enterprise.lead@company.com | Enterprise |
| midmarket.lead@company.com | Midmarket |
| channel.mgr@company.com | Channel Partners |

---

*Dashboard design follows Deloitte internal BI guidelines for Financial Services dashboards.*
