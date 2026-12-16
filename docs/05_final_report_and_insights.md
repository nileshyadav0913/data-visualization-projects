# 4.6 Loan Default Analysis and Risk Dashboard — Final Report & Insights Summary

## 1. Abstract
This project delivers an end-to-end credit risk analytics and reconciliation pipeline for a banking loan portfolio spanning `2023–2025`. Starting from messy raw borrower (`4,225` rows) and loan (`5,045` rows) datasets containing missing/invalid incomes, extreme loan amounts, mixed date formats, duplicate IDs, and inconsistent loan status codes, the Python cleaning pipeline remediated all defects without silently dropping valid records and produced a normalized 5-table star schema (`5,000` unique loans, `4,200` unique borrowers). Cross-tool verification across Python (`pandas`), SQLite, Oracle SQL scripts, and BI specifications confirmed 100% reconciliation at **737 defaults** (**14.74%** overall default rate; **16.32%** completed-loan default rate) on **\$81,160,149.00** in funded principal (**\$11,631,600.00** defaulted principal).

## 2. Problem Statement
Fragmented underwriting and reporting pipelines often fail to reconcile default counts when raw loan feeds suffer from missing borrower income, extreme loan amount outliers, and non-standardized status codes. This project establishes automated Python feature checks, deterministic composite risk-band scoring, SQL risk-band queries (SQLite and Oracle), and multi-drill-down BI dashboards so credit managers can pinpoint loss drivers accurately.

## 3. Data and Cleaning Summary
All fixes were logged in [reports/data_quality_log.csv](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/reports/data_quality_log.csv):

| Issue | Rule Applied | Rows Affected |
| :--- | :--- | :---: |
| Duplicate `borrower_id` rows | Keep first occurrence per `borrower_id` and remove exact duplicates | 25 |
| Inconsistent `region` casing/whitespace | Trim whitespace and convert region to Title Case | 60 |
| Inconsistent `home_ownership` text & `OTHER` | Trim, uppercase, and map `OTHER` to `RENT` mode | 90 |
| Missing `annual_income` (`NaN`/blank) | Impute median by `(region, home_ownership)` and set `income_imputed_flag=1` | 210 |
| Invalid non-positive `annual_income` (`<= 0`) | Replace `<=0` income with `(region, home_ownership)` median and flag | 25 |
| Duplicate `loan_id` rows | Keep first occurrence per `loan_id` and remove exact duplicates | 45 |
| Inconsistent `grade` casing/whitespace | Trim whitespace and uppercase grade codes (`A`–`G`) | 80 |
| Inconsistent `purpose` formatting | Trim, lowercase, and replace spaces with underscores | 110 |
| Inconsistent `loan_status` codes | Map all variants to canonical `{Fully Paid, Charged Off, Current, Late}` | 420 |
| Non-ISO `issue_date` formats | Standardize `YYYY/MM/DD` and `DD-MM-YYYY` to `YYYY-MM-DD` | 90 |
| Negative `loan_amount` values | Convert via `abs()` bounded to `[1000, 40000]` and flag outlier | 8 |
| Zero `loan_amount` values | Impute with median `loan_amount` by grade and flag outlier | 5 |
| Extreme `loan_amount` outliers (`> $50,000`) | Cap at `\$40,000` policy ceiling and set `amount_outlier_flag=1` | 22 |
| Missing/out-of-range `interest_rate` | Impute invalid rates (`<4%` or `>35%`) using grade median | 20 |
| Out-of-range `dti` (`<0%` or `>50%`) | Impute invalid DTI using grade median | 20 |

## 4. Design
A 5-table star schema centers on `fact_loans` (`5,000` rows) linked via surrogate integer keys to `dim_borrower` (`4,200` rows), `dim_loan_product` (`190` rows), `dim_risk_band` (`4` rows), and `dim_date` (`1,096` rows). A deterministic **Composite Risk Score (0–100)** combines Grade points (`A=10` to `G=92`), DTI adjustments (`+10` for `DTI >= 25%`, `+5` for `18–24.99%`), and Income Band adjustments (`+8` Low, `+3` Lower-Middle, `-5` High), assigning every loan to `Low Risk (<28)`, `Moderate Risk (28–47)`, `Elevated Risk (48–67)`, or `High Risk (>=68)`.

## 5. Implementation
- **Python Pipeline:** [generate_data.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/scripts/generate_data.py), [clean_data.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/scripts/clean_data.py), [compute_kpis.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/scripts/compute_kpis.py), and [loan_default_analysis.ipynb](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/notebooks/loan_default_analysis.ipynb).
- **SQL Layer:** [schema.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/schema.sql), [queries.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/queries.sql), [run_sql.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/scripts/run_sql.py), plus Oracle scripts in [01_ddl.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/01_ddl.sql), [02_load.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/02_load.sql), [03_queries.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/03_queries.sql), and [04_views.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/04_views.sql).
- **BI & Dashboards:** [streamlit_app.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/app/streamlit_app.py) and [04_power_bi_and_excel_guide.md](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/docs/04_power_bi_and_excel_guide.md).

## 6. Results (Verified & Reconciled Across Python & SQL)

### 6.1 Portfolio Headline Metrics
| Metric | Value |
| :--- | :---: |
| Total Originated Loans | `5,000` |
| Total Defaults (`Charged Off`) | `737` |
| Overall Default Rate | `14.74%` |
| Completed Loans (`Fully Paid` + `Charged Off`) | `4,515` |
| Completed-Loan Default Rate | `16.32%` |
| Total Funded Principal | `\$81,160,149.00` |
| Defaulted Principal | `\$11,631,600.00` |
| Principal Loss Rate | `14.33%` |
| Average Loan Amount / Interest Rate / DTI | `\$16,232.03` / `14.15%` / `17.39%` |

### 6.2 Default Rate by Credit Grade
| Grade | Loans | Defaults | Default Rate (%) | Avg Interest Rate (%) | Total Funded (\$) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| A | 815 | 43 | 5.28% | 7.23% | \$13,369,935 |
| B | 1,311 | 134 | 10.22% | 10.58% | \$21,110,294 |
| C | 1,232 | 164 | 13.31% | 14.13% | \$20,114,798 |
| D | 848 | 146 | 17.22% | 17.92% | \$13,673,794 |
| E | 445 | 117 | 26.29% | 21.37% | \$7,157,100 |
| F | 250 | 91 | 36.40% | 24.47% | \$4,183,828 |
| G | 99 | 42 | 42.42% | 28.02% | \$1,550,400 |

### 6.3 Default Rate by Borrower Income Band
| Income Band | Loans | Defaults | Default Rate (%) | Avg DTI (%) | Defaulted Principal (\$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Low (<40k) | 355 | 62 | 17.46% | 21.68% | \$768,800 |
| Lower-Middle (40k-75k) | 2,167 | 322 | 14.86% | 18.07% | \$4,651,600 |
| Upper-Middle (75k-120k) | 1,816 | 275 | 15.14% | 16.99% | \$4,474,900 |
| High (>=120k) | 662 | 78 | 11.78% | 13.92% | \$1,736,300 |

### 6.4 Default Rate by Loan Purpose
| Purpose | Loans | Defaults | Default Rate (%) | Total Funded (\$) | Defaulted Principal (\$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| small_business | 413 | 81 | 19.61% | \$6,795,900 | \$1,306,800 |
| medical | 314 | 56 | 17.83% | \$5,074,000 | \$902,400 |
| debt_consolidation | 2,060 | 303 | 14.71% | \$33,722,850 | \$4,823,300 |
| credit_card | 1,038 | 144 | 13.87% | \$16,621,126 | \$2,232,400 |
| education | 254 | 35 | 13.78% | \$3,981,514 | \$557,300 |
| home_improvement | 634 | 82 | 12.93% | \$10,325,722 | \$1,228,800 |
| auto | 287 | 36 | 12.54% | \$4,639,037 | \$580,600 |

### 6.5 Composite Risk-Band Performance
| Risk Band | Loans | Portfolio Share | Defaults | Share of All Defaults | Default Rate (%) | Total Funded (\$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Low Risk (<28) | 1,648 | 32.96% | 117 | 15.88% | 7.10% | \$27,774,579 |
| Moderate Risk (28-47) | 1,654 | 33.08% | 214 | 29.04% | 12.94% | \$26,636,333 |
| Elevated Risk (48-67) | 1,046 | 20.92% | 192 | 26.05% | 18.36% | \$16,510,809 |
| High Risk (>=68) | 652 | 13.04% | 214 | 29.04% | 32.82% | \$10,238,428 |

## 7. Insights and Recommendations
1. **Concentrated Loss in High-Risk Tier:** The `High Risk` band accounts for **13.04%** of loan count (`652` loans) but generates **29.04%** of all defaults (`214` defaults) at a **32.82%** default rate—over **4.6x** the `Low Risk` rate (`7.10%`). *Action:* Mandate manual credit review and lower exposure limits for scores `>= 68`.
2. **Grades E–G Underpricing Risk:** Default rates escalate sharply from **5.28%** (Grade A) to **26.29%** (E), **36.40%** (F), and **42.42%** (G). *Action:* Tighten eligibility in Grades E–G or require co-signers/collateral when `DTI >= 25%`.
3. **Small Business & Medical Purpose Risk vs. Debt Consolidation Volume:** `small_business` (`19.61%`) and `medical` (`17.83%`) exhibit the highest default incidence, while `debt_consolidation` drives the largest absolute loss (**\$4,823,300** defaulted principal). *Action:* Require cash-flow verification for `small_business` loans and income verification on large `debt_consolidation` tickets.
4. **Low-Income DTI Pressure:** `Low (<40k)` borrowers carry both the highest average DTI (`21.68%`) and highest default rate (`17.46%`), vs. `High (>=120k)` borrowers (`13.92%` DTI, `11.78%` default rate). *Action:* Enforce a `25%` DTI cap for `Low (<40k)` applicants.

## 8. Testing & Verification
Automated checks in [tests/test_pipeline.py](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/tests/test_pipeline.py) (`6/6 PASS`, saved in [reports/test_results.csv](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/reports/test_results.csv)) confirmed zero duplicate keys, zero missing values across `121,442` cells, valid banking ranges, 100% referential integrity, and exact Python-to-SQLite reconciliation across portfolio totals and Grade/Income Band/Purpose segments.

## 9. Limitations
- Uses a reproducible synthetic dataset (`SEED=42`) rather than live core-banking records; recent `2025 H2` originations include `Current`/`Late` loans whose final payoff/charge-off outcomes are not yet mature (`14.74%` overall vs `16.32%` completed-loan default rate).
- Power BI `.pbix` binary packaging requires opening Power BI Desktop manually following [04_power_bi_and_excel_guide.md](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/docs/04_power_bi_and_excel_guide.md).

## 10. Conclusion
Combining automated Python feature checks, an auditable data-quality log, star-schema SQL (Oracle & SQLite), and multi-drill-down BI metrics eliminates cross-tool reporting discrepancies and surfaces clear, quantifiable underwriting actions to curb credit losses.

## 11. References
1. LendingClub Loan Data (Kaggle, CC0 / Public Domain): `https://www.kaggle.com/datasets/wordsforthewise/lending-club`
2. Give Me Some Credit (Kaggle): `https://www.kaggle.com/c/GiveMeSomeCredit`
3. U.S. SBA 7(a) & 504 Loan Data (Public Domain): `https://data.sba.gov/dataset/7-a-504-foia`
