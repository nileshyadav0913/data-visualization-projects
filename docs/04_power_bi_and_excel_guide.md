# Power BI Desktop & Excel Implementation Guide

This guide covers building the interactive **Power BI (.pbix) Risk Dashboard** (with slicers, composite risk bands, and 3+ drill-downs) and the **Excel Power Query + Pivot Table** cross-check workbook from `data/clean/*.csv`.

---

## Part A: Power BI Desktop Setup (Prompt 12)

### 1. Load Cleaned Star-Schema CSVs
1. Open **Power BI Desktop** -> **Home** -> **Get data** -> **Text/CSV**.
2. Load all five files from `data/clean/`:
   - `fact_loans.csv`
   - `dim_borrower.csv`
   - `dim_loan_product.csv`
   - `dim_risk_band.csv`
   - `dim_date.csv`
3. Click **Transform Data** to open Power Query Editor and verify data types:
   - `fact_loans[loan_amount]`, `installment`, `total_payment`, `dim_borrower[annual_income]` -> **Decimal Number / Fixed Decimal**
   - `fact_loans[issue_date]`, `dim_date[full_date]` -> **Date**
   - `fact_loans[is_default]`, `dim_date[date_key]`, `borrower_key`, `product_key`, `risk_band_key` -> **Whole Number**
4. Click **Close & Apply**.

### 2. Configure Star-Schema Relationships
1. Open **Model view** (left sidebar).
2. Arrange `fact_loans` in the center and the 4 `dim_*` tables around it.
3. Verify/create four **One-to-Many (`1:*`)**, **Single cross-filter direction** relationships:
   - `dim_borrower[borrower_key]` (1) -> `fact_loans[borrower_key]` (*)
   - `dim_loan_product[product_key]` (1) -> `fact_loans[product_key]` (*)
   - `dim_risk_band[risk_band_key]` (1) -> `fact_loans[risk_band_key]` (*)
   - `dim_date[date_key]` (1) -> `fact_loans[date_key]` (*)

### 3. Mark the Date Table
1. Select `dim_date` in the **Data** pane -> **Table tools** -> **Mark as date table** -> **Mark as date table**.
2. Choose `full_date` as the Date column and click **OK**.
3. Sort `dim_risk_band[risk_band]` by `dim_risk_band[risk_tier_order]` (`Column tools -> Sort by column`) so charts always order `Low Risk -> Moderate Risk -> Elevated Risk -> High Risk`.

### 4. DAX Measures (with One-Line Explanations)
Create a dedicated `_Measures` table (`Home -> Enter Data -> Load`) and add these measures:

```dax
-- Total originated loan contracts in filter context
Total Loans = COUNTROWS(fact_loans)

-- Total defaulted (Charged Off) loan count reconciled to Python & SQL
Total Defaults = SUM(fact_loans[is_default])

-- Overall portfolio default rate percentage
Default Rate % = DIVIDE([Total Defaults], [Total Loans], 0)

-- Completed-loan default rate excluding active Current and Late loans
Completed Default Rate % =
DIVIDE(
    [Total Defaults],
    CALCULATE(COUNTROWS(fact_loans), fact_loans[loan_status] IN {"Fully Paid", "Charged Off"}),
    0
)

-- Total funded loan principal in USD
Total Funded Principal = SUM(fact_loans[loan_amount])

-- Gross principal dollars on defaulted loans
Defaulted Principal = CALCULATE(SUM(fact_loans[loan_amount]), fact_loans[is_default] = 1)

-- Dollar-weighted principal loss percentage
Principal Loss Rate % = DIVIDE([Defaulted Principal], [Total Funded Principal], 0)

-- Weighted average borrower interest rate
Avg Interest Rate % = AVERAGE(fact_loans[interest_rate])

-- Month-over-Month change in Default Rate (percentage points)
MoM Default Rate Change =
VAR PrevMonthRate =
    CALCULATE([Default Rate %], DATEADD(dim_date[full_date], -1, MONTH))
RETURN
    [Default Rate %] - PrevMonthRate

-- Share of loans falling into High Risk band (Composite Score >= 68)
High Risk Share % =
DIVIDE(
    CALCULATE([Total Loans], dim_risk_band[risk_band] = "High Risk"),
    [Total Loans],
    0
)
```

---

## Part B: 3-Page Power BI Report Layout & 3+ Drill-Downs (Prompt 13 & Project 4.6)

### Global Slicers (Synced Across All 3 Pages)
- `dim_date[year]` (Tile/Dropdown)
- `dim_borrower[region]` (Dropdown)
- `dim_risk_band[risk_band]` (Horizontal Slicer)
- `dim_loan_product[grade]` & `dim_loan_product[purpose]`

### Page 1: Executive Portfolio Overview
- **Top Row (4 KPI Cards):** `Total Loans` (`5,000`), `Total Defaults` (`737`), `Default Rate %` (`14.74%`), `Defaulted Principal` (`$11,631,600`).
- **Visual 1 (Line & Clustered Column Chart):** Monthly Originations (`Total Loans`) & `Default Rate %` by `dim_date[year_month]`.
- **Visual 2 (Clustered Column Chart):** `Default Rate %` by `dim_risk_band[risk_band]` (sorted `Low` -> `High Risk`).
- **Visual 3 (Donut Chart):** `Total Funded Principal` by `fact_loans[loan_status]`.

### Page 2: Credit Grade, Purpose & Risk-Band Matrix (Drill-Downs 1 & 2)
- **Visual 1 (Bar Chart with Drill-Down Hierarchy 1):** `Risk Band -> Credit Grade -> Sub-Grade -> Loan Purpose` (`Default Rate %` & `Total Defaults`).
- **Visual 2 (Horizontal Bar Chart):** `Default Rate %` & `Defaulted Principal` by `dim_loan_product[purpose]`.
- **Visual 3 (Matrix):** `dim_loan_product[grade]` (Rows) x `dim_borrower[income_band]` (Columns) showing `Default Rate %` with conditional background heatmap.
- **Visual 4 (Scatter Plot):** `Avg Interest Rate %` (X) vs `Default Rate %` (Y), bubble size = `Total Funded Principal`, legend = `grade`.

### Page 3: Borrower Income, Geography & Time Drill-Downs (Drill-Down 3 + Drill-Through)
- **Visual 1 (Clustered Bar with Drill-Down Hierarchy 2):** `Region -> State Code -> Income Band` showing `Default Rate %` and `Total Funded Principal`.
- **Visual 2 (Line Chart with Drill-Down Hierarchy 3):** `Year -> Quarter -> Month` showing `Default Rate %` and `MoM Default Rate Change`.
- **Visual 3 (Table / Problem Segment Watchlist):** Top high-risk `(region, income_band, purpose)` segments where `Default Rate % >= 20%`.
- **Drill-Through Page (`Loan Audit Detail`):** Add `dim_loan_product[grade]` and `dim_risk_band[risk_band]` as drill-through fields to inspect individual `loan_id`, `borrower_id`, `annual_income`, `loan_amount`, `dti`, `risk_score`, `amount_outlier_flag`, and `loan_status`.

### Readable Color Formatting Tips
- Use an accessible, high-contrast risk palette: `#16A34A` (Low Risk), `#EAB308` (Moderate Risk), `#F97316` (Elevated Risk), `#B91C1C` (High Risk), and neutral slate `#475569` for volume bars.
- Format all percentage measures to `0.00%` and currency measures to `$#,##0`.
- Maintain at least 4.5:1 text contrast on dark headers (`#0F172A` with `#FFFFFF` titles) and disable distracting chart gridlines.

---

## Part C: Excel Power Query & Pivot Cross-Check Guide (Prompt 14)

### 1. Power Query Cleaning Steps (on `data/raw/raw_borrowers.csv` & `raw_loans.csv`)
1. **Data -> Get Data -> From File -> From Text/CSV** -> select `raw_loans.csv` -> **Transform Data**.
2. **Remove Duplicates:** Select `loan_id` -> **Home -> Remove Rows -> Remove Duplicates**.
3. **Fix Text:** Select `grade`, `purpose`, `loan_status` -> **Transform -> Format -> Trim**; apply **UPPERCASE** on `grade` and standardize `loan_status` via **Replace Values** (`default`, `CO`, `charged_off` -> `Charged Off`; `FP`, `PAID`, `fully paid` -> `Fully Paid`; `CURR`, `Active` -> `Current`; `30+ DPD`, `LATE` -> `Late`).
4. **Cap Extreme Amounts:** Add Conditional Column (`if [loan_amount] > 50000 then 40000 else if [loan_amount] < 0 then Number.Abs([loan_amount]) else [loan_amount]`).
5. **Merge Borrower Income:** Repeat duplicate removal & missing/<=0 income median replacement on `raw_borrowers.csv`, merge on `borrower_id`, and **Close & Load** to Excel Table `Loans_Clean`.

### 2. Pivot Tables & Slicers
Create three Pivot Tables on a `Dashboard` sheet from `Loans_Clean` (or `data/clean/loans_clean.csv`):
1. **Pivot 1 (By Grade):** Rows = `grade`, Values = `Count of loan_id`, `Sum of is_default`, Calculated Field `Default Rate = is_default / loan_id`.
2. **Pivot 2 (By Income Band):** Rows = `income_band`, Values = `Count of loan_id`, `Sum of is_default`, `Average of dti`.
3. **Pivot 3 (By Purpose & Risk Band):** Rows = `risk_band`, Columns = `purpose`, Values = `Sum of is_default`.
4. Insert **Slicers** (`Insert -> Slicer`) for `year`, `region`, `grade`, and `risk_band`, and link all slicers via **Report Connections** to all three Pivot Tables.

### 3. Excel Cross-Check Formulas (Reconciliation Block)
Place these formulas in cells `B2:B6` of a `Reconciliation` tab referencing `Loans_Clean` to confirm 100% match with Python & SQL (`5,000` loans, `737` defaults, `14.74%`, `$81,160,149`):

```excel
Total Loans:          =COUNTA(Loans_Clean[loan_id])
Total Defaults:       =COUNTIF(Loans_Clean[loan_status], "Charged Off")
Overall Default %:    =B3/B2
Total Funded ($):     =SUM(Loans_Clean[loan_amount])
Defaulted Prin. ($):  =SUMIFS(Loans_Clean[loan_amount], Loans_Clean[loan_status], "Charged Off")
```
