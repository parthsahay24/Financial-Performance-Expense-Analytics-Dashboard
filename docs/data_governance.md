# Data Governance & RBAC Policy
## Financial Performance & Expense Analytics Dashboard

**Policy Version:** 1.0  
**Classification:** Internal — Finance Department  
**Last Updated:** April 2026  
**Owner:** Analytics Team / Finance Data Steward  

---

## Overview

This document defines the **Role-Based Access Control (RBAC)** and **Row-Level Security (RLS)** policies applied to the Financial Performance & Expense Analytics Dashboard published on Tableau Server.

Access controls are implemented at two layers:
1. **Tableau Server Permissions** — controls who can view/edit/download the workbook
2. **Row-Level Security (User Filters)** — controls which data rows a user can see, even within the same published dashboard

---

## Data Classification

| Data Field | Classification | Rationale |
|-----------|---------------|-----------|
| Total_Net_Sales | Confidential | Corporate revenue data |
| Total_Profit | Confidential | Proprietary margin data |
| Profit_Margin_Pct | Confidential | Competitive intelligence risk |
| Budget_Target | Restricted | Internal planning data |
| Budget_Variance | Restricted | Internal planning data |
| Segment, Country | Internal | Business unit identifiers |
| Total_Units_Sold | Internal | Sales volume data |

> **Confidential:** Accessible only to Finance leadership and designated Segment Managers  
> **Restricted:** Accessible only to Finance leadership; Segment Managers see their own segment only  
> **Internal:** Accessible to all authenticated Tableau Server users in Finance group

---

## Role Definitions

### Role 1: Finance Administrator
**Users:** CFO, VP Finance, Finance Director, Analytics Team  
**Data Access:** Full access — all Segments, all Countries, all Fiscal Years  
**Tableau Permissions:** View, Download, Edit, Publish  
**Dashboard Access:** All 3 sheets (Executive Summary, Segment Deep Dive, Country & Budget)

### Role 2: Segment Manager
**Users:** Individual business segment heads  
**Data Access:** Restricted to their own `Segment` value only  
**Tableau Permissions:** View only — no Download, no Edit  
**Dashboard Access:** Sheet 1 (filtered to their segment), Sheet 2 only

### Role 3: Country Lead
**Users:** Regional/country-level finance leads  
**Data Access:** Restricted to their `Country` value across all Segments  
**Tableau Permissions:** View only — no Download, no Edit  
**Dashboard Access:** Sheet 3 (Country & Budget Analysis), Sheet 1 (filtered)

### Role 4: Read-Only Viewer
**Users:** HR, admin staff with occasional reporting needs  
**Data Access:** Aggregated totals only (no Segment/Country breakdown)  
**Tableau Permissions:** View only — top-level KPI cards only  
**Dashboard Access:** Sheet 1 KPI row only (via custom dashboard view)

---

## Row-Level Security Implementation (Tableau Server)

### Method: User Filters on Data Source

User Filters in Tableau are implemented at the **data source level** to prevent extraction-level bypass.

#### Step-by-Step Setup

**In Tableau Desktop:**

1. Connect to `financial_cleaned.csv` and publish as a Tableau Data Source (`.tdsx`)
2. Go to **Server** menu → **Create User Filter**
3. Select field: `Segment`
4. In the User Filter dialog:
   - Map each Tableau Server username to their permitted `Segment` value(s)
   - Leave `Finance Admin` users mapped to **All Values**

5. Save the filter — it creates a calculated field named `[User_Segment_Filter]`:
```tableau
// Auto-generated User Filter (do not edit manually)
ISMEMBEROF("Finance Admins") OR
([Segment] = CASE USERNAME()
  WHEN "gov.manager@company.com" THEN "GOVERNMENT"
  WHEN "smb.manager@company.com" THEN "SMALL BUSINESS"
  WHEN "enterprise.lead@company.com" THEN "ENTERPRISE"
  WHEN "midmarket.lead@company.com" THEN "MIDMARKET"
  WHEN "channel.mgr@company.com" THEN "CHANNEL PARTNERS"
  ELSE ""  // No access — returns empty dataset
END)
```

6. Apply this as a **Data Source Filter** (not a View Filter):
   - In the Data Source tab: **Add** → **Add Filter** → select `[User_Segment_Filter]` = TRUE

7. For Country-level RLS (Role 3), create a second User Filter on `Country` field with same pattern.

**Publishing:**
- Publish with **Embed Password: OFF** (force users to authenticate via Tableau Server SSO)
- Set **Permissions** on the published data source to match role definitions above

---

## Access Control Matrix

| Permission | Finance Admin | Segment Manager | Country Lead | Read-Only |
|-----------|:-------------:|:---------------:|:------------:|:---------:|
| View Executive Summary | ✅ All data | ✅ Own segment | ✅ Own country | ✅ Totals only |
| View Segment Deep Dive | ✅ All data | ✅ Own segment | ❌ | ❌ |
| View Country & Budget | ✅ All data | ❌ | ✅ Own country | ❌ |
| Download Data Extract | ✅ | ❌ | ❌ | ❌ |
| Edit / Publish | ✅ | ❌ | ❌ | ❌ |
| View Budget Targets | ✅ | ✅ (own only) | ✅ (own only) | ❌ |
| View Profit Margins | ✅ | ✅ (own only) | ✅ (own only) | ❌ |

---

## Data Retention & Refresh Policy

| Item | Policy |
|------|--------|
| Raw data retention | 3 years (aligned with financial audit cycle) |
| Processed data refresh | Alteryx workflow scheduled: every Monday 6:00 AM |
| Tableau extract refresh | Automated via Tableau Server schedule: every Monday 8:00 AM |
| Audit logs | Tableau Server admin logs retained 1 year |
| User access review | Quarterly — Finance Data Steward + IT Security |

---

## Audit & Compliance

- All dashboard views are logged in Tableau Server Admin → Views Audit
- Data download events trigger an automatic email alert to the Finance Data Steward
- User filter assignments are reviewed quarterly and updated when team members change roles
- This governance document must be updated whenever RLS rules or role definitions change

---

## References

- [Tableau Row-Level Security Guide](https://help.tableau.com/current/server/en-us/rls_options_overview.htm)
- [Tableau Server Permissions Reference](https://help.tableau.com/current/server/en-us/permissions.htm)
- Internal Finance Data Policy v2.3 (available on company SharePoint)

---

*Approved by: Finance Data Steward | Analytics Team Lead*  
*Next review date: July 2026*
