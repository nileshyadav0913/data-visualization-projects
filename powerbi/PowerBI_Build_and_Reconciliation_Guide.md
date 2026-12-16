# Power BI Desktop Build & Reconciliation Guide (`Loan_Default_Risk_Dashboard.pbix`)

> **Important Status Note:** Power BI `.pbix` files use a proprietary binary/VertiPaq format that can only be compiled and saved inside **Microsoft Power BI Desktop** (not installed in this environment). Follow these beginner-friendly steps to assemble and save `powerbi/Loan_Default_Risk_Dashboard.pbix` and verify every number against Python and SQLite.

---

## Step 1: Import All Cleaned CSV Files
1. Open **Power BI Desktop** -> click **Get data** -> **Text/CSV**.
2. Import all 5 star-schema files from `data/clean/`:
   - `fact_loans.csv`
   - `dim_borrower.csv`
   - `dim_loan_product.csv`
   - `dim_risk_band.csv`
   - `dim_date.csv`
3. Click **Transform Data** to verify column data types in Power Query:
   - `fact_loans`: `loan_amount`, `interest_rate`, `dti`, `installment`, `total_payment` = **Decimal Number**; `issue_date` = **Date**; `borrower_key`, `product_key`, `risk_band_key`, `date_key`, `risk_score`, `amount_outlier_flag`, `is_default` = **Whole Number**.
   - `dim_date`: `full_date` = **Date**; `date_key`, `year`, `month_num` = **Whole Number**.
   - `dim_borrower`: `annual_income` = **Decimal Number**; `borrower_key`, `emp_length_years`, `income_imputed_flag` = **Whole Number**.
4. Click **Close & Apply**.

---

## Step 2: Create Star Schema Relationships
1. Switch to **Model view** (left icon bar).
2. Place `fact_loans` in the center and arrange the 4 dimensions around it.
3. Confirm these 4 **One-to-Many (`1:*`)**, **Single** cross-filter relationships:
   - `dim_borrower[borrower_key]` (1) -> `fact_loans[borrower_key]` (*)
   - `dim_loan_product[product_key]` (1) -> `fact_loans[product_key]` (*)
   - `dim_risk_band[risk_band_key]` (1) -> `fact_loans[risk_band_key]` (*)
   - `dim_date[date_key]` (1) -> `fact_loans[date_key]` (*)

---

## Step 3: Create & Mark the Proper Date Table + Sort Columns
1. Select `dim_date` -> **Table tools** -> **Mark as date table** -> choose `full_date` -> **OK**.
2. In **Data view**, add a calculated column in `dim_date`:
   ```dax
   YearMonthSort = dim_date[year] * 100 + dim_date[month_num]
   ```
   Select `dim_date[year_month]` -> **Sort by column** -> `YearMonthSort`.
3. Select `dim_risk_band[risk_band]` -> **Sort by column** -> `risk_tier_order`.
4. Add `IncomeBandOrder` in `dim_borrower` (see `powerbi/dax_measures.dax`) and sort `dim_borrower[income_band]` by `IncomeBandOrder`.

---

## Step 4: Add & Format DAX Measures
1. Click **Home** -> **Enter Data** -> create an empty table named `_Measures`.
2. Copy each measure from [dax_measures.dax](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/powerbi/dax_measures.dax) into `_Measures`.
3. Set formatting:
   - `Default Rate %`, `Completed Default Rate %`, `Principal Loss Rate %`, `Avg Interest Rate %`, `Avg DTI %`, `Portfolio Share %`, `High Risk Share %` -> **Percentage (`0.00%`)**
   - `Total Funded Principal`, `Defaulted Principal`, `Avg Loan Amount` -> **Currency (`$#,##0`)**
   - `Total Loans`, `Total Defaults`, `Completed Loans` -> **Whole Number (`#,##0`)**

---

## Step 5: Build 3 Interactive Pages, Hierarchies & Drill-Through
Add synced slicers across all 3 pages for `dim_date[year]`, `dim_borrower[region]`, `dim_risk_band[risk_band]`, `dim_loan_product[grade]`, and `dim_loan_product[purpose]`.

### Create 3 Drill-Down Hierarchies (Right-click field -> Create hierarchy)
1. **Risk Hierarchy (`dim_risk_band` / `fact_loans` or `dim_loan_product`):** In `loans_clean` or via nested visual axes: `dim_risk_band[risk_band]` -> `dim_loan_product[grade]` -> `dim_loan_product[sub_grade]` -> `dim_loan_product[purpose]`.
2. **Geography & Income Hierarchy:** `dim_borrower[region]` -> `dim_borrower[state_code]` -> `dim_borrower[income_band]`.
3. **Calendar Hierarchy (`dim_date`):** `year` -> `quarter` -> `month_name`.

### Page 1: Executive Portfolio Overview
- **4 KPI Cards:** `Total Loans`, `Total Defaults`, `Default Rate %`, `Defaulted Principal`.
- **Line & Clustered Column Chart:** X = `dim_date[year_month]`, Column Y = `Total Loans`, Line Y = `Default Rate %`.
- **Clustered Column Chart:** X = `dim_risk_band[risk_band]`, Y = `Default Rate %`.
- **Donut Chart:** Legend = `fact_loans[loan_status]`, Values = `Total Funded Principal`.

### Page 2: Grade, Purpose & Risk-Band Matrix
- **Clustered Bar Chart (Drill-Down 1):** Axis = `Risk Band` + `Grade` + `Sub-Grade` + `Purpose` (enable Drill-Down arrow), Value = `Default Rate %`.
- **Horizontal Bar Chart:** Y = `dim_loan_product[purpose]`, X = `Default Rate %`, Tooltip = `Defaulted Principal`.
- **Matrix Heatmap:** Rows = `dim_loan_product[grade]`, Columns = `dim_borrower[income_band]`, Values = `Default Rate %`.

### Page 3: Regional Income & Time Trends (+ Drill-Through)
- **Clustered Bar Chart (Drill-Down 2):** Axis = `Region` -> `State Code` -> `Income Band`, Values = `Default Rate %`.
- **Line Chart (Drill-Down 3):** Axis = `Year` -> `Quarter` -> `Month`, Values = `Default Rate %` & `MoM Default Rate Change (pp)`.
- **Drill-Through Page (`Loan Audit Detail`):** Set Page type = **Drill-through**, drag `dim_loan_product[grade]` and `dim_risk_band[risk_band]` into Drill-through fields, and display a Table visual with `loan_id`, `borrower_id`, `annual_income`, `loan_amount`, `dti`, `risk_score`, `amount_outlier_flag`, and `loan_status`.

---

## Step 6: Save & Reconcile Against Python and SQLite
Save the file as `powerbi/Loan_Default_Risk_Dashboard.pbix`, clear all slicers, and confirm these exact totals appear:

| Check | Expected Value (Python & SQLite) |
| :--- | :--- |
| **Total Loans** | `5,000` |
| **Total Defaults** | `737` |
| **Overall Default Rate %** | `14.74%` |
| **Completed Default Rate %** | `16.32%` (`4,515` completed loans) |
| **Total Funded Principal** | `$81,160,149` |
| **Defaulted Principal** | `$11,631,600` |
| **Grade A / Grade G Default Rate %** | `5.28%` / `42.42%` |
| **Low Risk / High Risk Default Rate %** | `7.10%` / `32.82%` |
| **Low (<40k) / High (>=120k) Income Default Rate %** | `17.46%` / `11.78%` |
| **small_business Default Rate %** | `19.61%` (`81` defaults) |
