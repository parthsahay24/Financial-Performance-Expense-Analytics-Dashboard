# Alteryx Workflow Documentation
## Financial Performance & Expense Analytics Dashboard

**Workflow Name:** `FP_Expense_Analytics_ETL.yxmd`  
**Designer Version:** Alteryx Designer 23.x  
**Last Updated:** April 2026  
**Author:** Analytics Team  

---

## Workflow Overview

This workflow ingests raw financial CSV data, performs multi-step wrangling, joins against a budget targets reference table, computes derived KPIs, and outputs a clean analytics-ready dataset.

```
[Input: financial_data.csv]
        │
        ▼
[1. Data Cleansing Tool]
        │
        ▼
[2. Formula Tool – Date Parsing]
        │
        ▼
[3. Find & Replace – Segment Standardization]
        │
        ▼
[4. Filter Tool – Remove Invalid Records]
        │
        ▼
[5. Multi-Row Formula – Running Sales Total]
        │
        ▼
[6. Summarize Tool – Aggregate by Segment/Quarter]
        │
        ├────────────────────────┐
        ▼                        ▼
[7a. Main data stream]   [7b. Input: budget_targets.csv]
        │                        │
        └────────[Join Tool]─────┘
                      │
                      ▼
            [8. Formula Tool – KPI Flags]
                      │
                      ▼
            [9. Formula Tool – Profit Margin %]
                      │
                      ▼
              [10. Select Tool – Schema Enforce]
                      │
                      ▼
           [11. Output: financial_cleaned.csv]
```

---

## Step-by-Step Tool Configuration

---

### Step 1: Input Data Tool
**Tool:** Input Data  
**Purpose:** Connect to the raw source file  

**Configuration:**
- File: `data/raw/financial_data.csv`
- Record Limit: 0 (all records)
- Start Data Import on Line: 1
- First Row Contains Field Names: ✅
- Field Separator: Comma
- Character Set: UTF-8

**Expected Output:** 700 rows × 16 columns (raw schema)

---

### Step 2: Data Cleansing Tool
**Tool:** Data Cleansing  
**Purpose:** Fix common data quality issues in bulk  

**Configuration — check all of the following:**
- ✅ Replace Nulls with Blanks (String fields)
- ✅ Replace Nulls with 0 (Numeric fields)
- ✅ Remove Leading and Trailing Whitespace
- ✅ Remove All Whitespace (for `Segment`, `Country`, `Product` fields)
- ✅ Convert to Uppercase → `Country`, `Segment`
- ✅ Remove Duplicate Whitespace

**Fields to apply cleansing to:**
`Segment`, `Country`, `Product`, `Discount Band`, `Date`

---

### Step 3: Formula Tool — Date Parsing
**Tool:** Formula  
**Purpose:** Extract Month Number, Quarter, and Fiscal Year from the `Date` string  

**Add 3 new fields:**

**Field 1:** `Month_Num`  
- Type: Int16  
- Expression:
```
DateTimeMonth(DateTimeParse([Date], "%m/%d/%Y"))
```

**Field 2:** `Quarter`  
- Type: V_String (5)  
- Expression:
```
"Q" + ToString(IIF([Month_Num] <= 3, 1,
              IIF([Month_Num] <= 6, 2,
              IIF([Month_Num] <= 9, 3, 4))))
```

**Field 3:** `Fiscal_Year`  
- Type: V_String (7)  
- Expression:
```
"FY" + ToString(DateTimeYear(DateTimeParse([Date], "%m/%d/%Y")))
```

---

### Step 4: Find & Replace Tool
**Tool:** Find & Replace  
**Purpose:** Standardize inconsistent Segment and Discount Band values across source files  

**Configuration:**
- Find Field: `Segment`
- Replace Field: `Segment`  
- Match: Contains (Case Insensitive)

**Find & Replace Table:**

| Find | Replace With |
|------|-------------|
| Govt | Government |
| gov | Government |
| Sm Business | Small Business |
| sm biz | Small Business |
| Mid Market | Midmarket |
| midmkt | Midmarket |
| Chan | Channel Partners |
| Ent | Enterprise |

Do the same for `Discount Band`:

| Find | Replace With |
|------|-------------|
| none | None |
| low | Low |
| medium | Medium |
| med | Medium |
| high | High |

---

### Step 5: Filter Tool — Remove Invalid Records
**Tool:** Filter  
**Purpose:** Exclude records with zero or negative Units Sold, or missing Segment  

**Filter Expression (True = Keep):**
```
[Units Sold] > 0
AND !IsNull([Segment])
AND !IsEmpty([Segment])
AND [Gross Sales] >= 0
```

- **True branch** → continues to next step  
- **False branch** → connect to a **Browse Tool** labeled `Rejected_Records` for audit logging

---

### Step 6: Multi-Row Formula Tool
**Tool:** Multi-Row Formula  
**Purpose:** Calculate running cumulative Gross Sales per Segment (sorted by Date)  

**Pre-requisite:** Sort the data first using a **Sort Tool**:  
- Sort by: `Segment` (Ascending), `Date` (Ascending)

**Multi-Row Formula Configuration:**
- New Field Name: `Running_Gross_Sales`
- Type: Double
- Group By: `Segment`
- Expression:
```
IIF(ROW_POSITION = "First",
    [Gross Sales],
    [Row-1:Running_Gross_Sales] + [Gross Sales])
```

---

### Step 7: Summarize Tool
**Tool:** Summarize  
**Purpose:** Aggregate data to Segment + Country + Quarter + Fiscal_Year grain for the join  

**Group By Fields:**
- `Segment`
- `Country`
- `Quarter`
- `Fiscal_Year`

**Aggregations:**

| Field | Action | Output Name |
|-------|--------|-------------|
| Gross Sales | Sum | Total_Gross_Sales |
| Sales | Sum | Total_Net_Sales |
| COGS | Sum | Total_COGS |
| Profit | Sum | Total_Profit |
| Units Sold | Sum | Total_Units_Sold |
| Discounts | Sum | Total_Discounts |
| Manufacturing Price | Average | Avg_Mfg_Price |
| Sale Price | Average | Avg_Sale_Price |

---

### Step 8: Join Tool — Merge Budget Targets
**Tool:** Join  
**Purpose:** Bring in pre-defined budget targets to compute variance  

**Right Input:** `data/raw/budget_targets.csv`  
*(See Data Dictionary for schema — contains Segment, Country, Quarter, Fiscal_Year, Budget_Target)*

**Join Configuration:**
- Join on: `Segment` = `Segment` AND `Country` = `Country` AND `Quarter` = `Quarter` AND `Fiscal_Year` = `Fiscal_Year`  
- Join Type: **Left Outer Join** (keep all fact records even if no budget target exists)

**After Join — add a Formula Tool to handle nulls in Budget_Target:**
```
IIF(IsNull([Budget_Target]), [Total_Net_Sales] * 1.05, [Budget_Target])
```
*(Assumption: default budget = 5% above actuals when target not defined)*

---

### Step 9: Formula Tool — KPI Flags & Profit Margin
**Tool:** Formula (add 3 new derived fields)  

**Field 1:** `Profit_Margin_Pct`  
- Type: Double  
- Expression:
```
IIF([Total_Net_Sales] = 0, 0,
    ([Total_Profit] / [Total_Net_Sales]) * 100)
```

**Field 2:** `Budget_Variance`  
- Type: Double  
- Expression:
```
[Total_Net_Sales] - [Budget_Target]
```

**Field 3:** `Low_Margin_Flag`  
- Type: Bool  
- Expression:
```
[Profit_Margin_Pct] < 10
```

**Field 4:** `Variance_Pct`  
- Type: Double  
- Expression:
```
IIF([Budget_Target] = 0, 0,
    ([Budget_Variance] / [Budget_Target]) * 100)
```

---

### Step 10: Select Tool — Enforce Final Schema
**Tool:** Select  
**Purpose:** Drop staging columns, enforce data types, rename for Tableau compatibility  

**Final Output Schema:**

| Field Name | Type | Notes |
|-----------|------|-------|
| Segment | V_String(50) | Business unit |
| Country | V_String(50) | Geography |
| Quarter | V_String(5) | e.g., Q1 |
| Fiscal_Year | V_String(7) | e.g., FY2014 |
| Total_Gross_Sales | Double | Pre-discount revenue |
| Total_Discounts | Double | Total discount dollars |
| Total_Net_Sales | Double | Revenue after discounts |
| Total_COGS | Double | Cost of Goods Sold |
| Total_Profit | Double | Net profit |
| Total_Units_Sold | Int32 | Volume |
| Avg_Sale_Price | Double | Average selling price |
| Budget_Target | Double | Planned revenue target |
| Budget_Variance | Double | Actuals minus budget |
| Variance_Pct | Double | % over/under budget |
| Profit_Margin_Pct | Double | Profit % of net sales |
| Low_Margin_Flag | Bool | True if margin < 10% |

**Deselect / Remove:** `Date`, `Month Name`, `Month Number`, raw `Month_Num`, staging join keys

---

### Step 11: Output Data Tool
**Tool:** Output Data  
**Purpose:** Write the final cleaned dataset  

**Configuration:**
- File: `data/processed/financial_cleaned.csv`
- Output Options: Overwrite File (Roll-up Existing Output)
- Field Separator: Comma
- Write BOM: No
- Character Set: UTF-8

---

## Data Quality Checks (Post-Workflow)

After running the workflow, verify:

1. **Row count:** Output should have 150–250 rows (aggregated grain)
2. **Null check:** No nulls in `Segment`, `Country`, `Fiscal_Year`, `Quarter`
3. **Profit margin range:** All values between -100% and 100%
4. **Variance sanity:** Budget_Variance = Total_Net_Sales − Budget_Target (spot check 3 rows)
5. **Flag count:** Count of `Low_Margin_Flag = True` should be < 30% of records

---

## Alteryx Macros Used
- None (all standard OOTB tools for transparency and portability)

## Performance Notes
- Dataset is small (700 rows raw, ~250 aggregated) — no blocking tool optimization needed
- For production scale (1M+ rows), add **Block Until Done** between Sort and Multi-Row Formula
- Use **Cache and Run** during development to avoid re-reading input on each run

---

*Document maintained by Analytics Team. Last workflow validation: April 2026.*
