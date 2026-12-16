# Data-Quality Report

**Pipeline Script:** [scripts/clean_data.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/scripts/clean_data.py)  
**Audit Log CSV:** [reports/data_quality_log.csv](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/reports/data_quality_log.csv)

## 1. Record Retention & Audit Summary
- **Borrowers:** `4,225` raw rows -> `4,200` unique clean borrowers (`25` exact duplicate `borrower_id` rows removed; **0 valid borrowers dropped**).
- **Loans:** `5,045` raw rows -> `5,000` unique clean loans (`45` exact duplicate `loan_id` rows removed; **0 valid loans dropped**).
- **Flagging Policy:** Every imputed income sets `income_imputed_flag = 1` in `dim_borrower`; every adjusted loan amount sets `amount_outlier_flag = 1` in `fact_loans` so analysts can isolate or audit remediated rows at any time.

## 2. Automated Data-Quality Log (`data_quality_log.csv`)

| Issue | Rule Applied (One-Line Explanation) | Rows Affected |
| :--- | :--- | :---: |
| Duplicate `borrower_id` rows | Keep first occurrence per `borrower_id` and remove exact duplicates | 25 |
| Inconsistent `region` casing/whitespace | Trim whitespace and convert region to Title Case | 60 |
| Inconsistent `home_ownership` text & `OTHER` | Trim, uppercase, and map non-standard `OTHER` values to `RENT` mode | 90 |
| Missing `annual_income` (`NaN`/blank) | Impute with median `annual_income` by `(region, home_ownership)` and set `income_imputed_flag=1` | 210 |
| Invalid non-positive `annual_income` (`<= 0`) | Replace `<=0` income with median `annual_income` by `(region, home_ownership)` and flag | 25 |
| Duplicate `loan_id` rows | Keep first occurrence per `loan_id` and remove exact duplicates | 45 |
| Inconsistent `grade` casing/whitespace | Trim whitespace and uppercase grade codes (`A`–`G`) | 80 |
| Inconsistent `purpose` formatting | Trim whitespace, lowercase, and replace spaces with underscores | 110 |
| Inconsistent `loan_status` codes | Map all status variants (`default`, `CO`, `FP`, `PAID`, `CURR`, etc.) to canonical `{Fully Paid, Charged Off, Current, Late}` | 420 |
| Non-ISO `issue_date` formats | Parse `YYYY/MM/DD` and `DD-MM-YYYY` dates and standardize to ISO `YYYY-MM-DD` | 90 |
| Negative `loan_amount` values | Convert negative amounts via `abs()` bounded to `[1000, 40000]` and flag outlier | 8 |
| Zero `loan_amount` values | Impute zero `loan_amount` with median `loan_amount` by grade and flag outlier | 5 |
| Extreme `loan_amount` outliers (`> $50,000`) | Cap extreme loan amounts at `$40,000` policy ceiling and set `amount_outlier_flag=1` | 22 |
| Missing or out-of-range `interest_rate` (`<4%` or `>35%`) | Impute invalid interest rates using median `interest_rate` by grade | 20 |
| Out-of-range `dti` (`<0%` or `>50%`) | Impute out-of-range DTI values with median DTI by grade | 20 |

## 3. Post-Cleaning Feature Check Verification
All 6 verification checks in [tests/test_pipeline.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/tests/test_pipeline.py) passed:
- **0** duplicate keys across all 5 star-schema tables.
- **0** missing values across `121,442` total cells.
- **100%** of `fact_loans` records satisfy policy numeric ranges and referential integrity to `dim_borrower`, `dim_loan_product`, `dim_risk_band`, and `dim_date`.
