# 4.6 Loan Default Analysis and Risk Dashboard — Problem Statement, Synopsis, KPIs & SRS

## 1. Problem Statement
Retail and commercial lending portfolios suffer preventable credit losses when raw loan applications contain missing borrower incomes, extreme loan amounts, and inconsistent loan status codes that distort risk reporting across teams. Without unified risk-band rules and cross-tool reconciliation between Python analytics, SQL databases, and BI dashboards, credit officers struggle to identify which credit grades, income segments, and loan purposes drive defaults. This project builds an end-to-end banking credit risk pipeline that cleans and validates raw loan data, defines auditable risk bands, reconciles default counts across Python and SQL (Oracle/SQLite), and delivers interactive drill-down reporting for underwriting decisions.

## 2. Measurable Objectives
1. **Data Quality & Feature Validation:** Detect, log, and remediate 100% of injected data anomalies—including missing/non-positive borrower income (235 rows), extreme/invalid loan amounts (35 rows), inconsistent status codes (420 rows), and duplicate records (70 rows)—in `reports/data_quality_log.csv` without silently dropping valid records.
2. **Star-Schema Modeling & SQL Risk-Band Queries:** Design and populate a 5-table star schema (`fact_loans` + 4 dimension tables) in SQLite and Oracle SQL, executing 7 analytical queries (with `JOIN`, `GROUP BY`, `CASE`, and `LAG`) and 4 Oracle reporting views.
3. **Cross-Tool Reconciliation:** Achieve 100% numerical reconciliation (`5,000` loans, `737` defaults, `14.74%` overall default rate, `$81,160,149.00` funded principal) across Python, SQLite SQL, KPI JSON, and BI formulas via automated assertions in `tests/test_pipeline.py`.
4. **Interactive Risk Dashboard & Drill-Downs:** Deliver an interactive Streamlit app (`app/streamlit_app.py`) plus a 3-page Power BI & Excel dashboard specification featuring 4 KPI tiles, slicers, documented composite risk bands, and at least 3 drill-down hierarchies.

## 3. Five Business Questions
1. What is the overall portfolio default rate and defaulted principal exposure, and do counts reconcile identically across Python, SQL, and BI?
2. How do default rates and average interest rates vary across credit grades (`A`–`G`) and composite risk bands (`Low`, `Moderate`, `Elevated`, `High Risk`)?
3. Which borrower income bands (`Low <40k` to `High >=120k`) and debt-to-income (DTI) profiles exhibit the highest default incidence?
4. Which loan purposes (`small_business`, `medical`, `debt_consolidation`, etc.) contribute the highest default rate versus the largest total dollar loss?
5. How have monthly loan originations and default rates trended over 2023–2025, and which regional/income segments require tighter underwriting?

## 4. KPI Definitions & Risk-Band Rules
| KPI / Metric | Formula / Rule | Purpose |
| :--- | :--- | :--- |
| **Total Originated Loans** | `COUNT(loan_id)` | Portfolio volume baseline |
| **Total Defaults (`Charged Off`)** | `SUM(is_default)` where `loan_status = 'Charged Off'` | Core credit loss count reconciled across tools |
| **Overall Default Rate (%)** | `100 * SUM(is_default) / COUNT(*)` | Portfolio-wide default percentage |
| **Completed-Loan Default Rate (%)** | `100 * SUM(is_default) / COUNT(loan_status IN ('Fully Paid','Charged Off'))` | Excludes open `Current`/`Late` loans |
| **Defaulted Principal ($)** | `SUM(CASE WHEN is_default = 1 THEN loan_amount ELSE 0 END)` | Gross dollar principal exposed to default |
| **Principal Loss Rate (%)** | `100 * Defaulted Principal / Total Funded Principal` | Dollar-weighted loss ratio |
| **Composite Risk Score (0–100)** | `Grade Points (A=10..G=92) + DTI Adj (+10 if >=25, +5 if 18-24.99) + Income Adj (+8 Low, +3 Lower-Middle, -5 High)` | Transparent deterministic underwriting score |
| **Risk Bands** | `Low Risk (<28)`, `Moderate Risk (28-47)`, `Elevated Risk (48-67)`, `High Risk (>=68)` | 4-tier credit governance segmentation |

## 5. Public Dataset References (Prompt 4)
1. **LendingClub Loan Data (Kaggle / Public Archive)** — Licence: CC0 / Public Domain — `https://www.kaggle.com/datasets/wordsforthewise/lending-club` (reference schema for grade, sub-grade, annual income, DTI, purpose, and loan status).
2. **Give Me Some Credit (Kaggle Competition Dataset)** — Licence: Competition Terms (Educational / Research) — `https://www.kaggle.com/c/GiveMeSomeCredit` (benchmark for income missingness, debt ratios, and delinquency risk).
3. **U.S. SBA 7(a) & 504 Loan Data** — Licence: U.S. Government Public Domain — `https://data.sba.gov/dataset/7-a-504-foia` (benchmark for small-business default outcomes and regional exposure).
*Note: For deterministic reproducibility (`SEED = 42`) and controlled injection of missing incomes, extreme loan amounts, and inconsistent status codes, this workspace generates `data/raw/raw_borrowers.csv` and `data/raw/raw_loans.csv` modeled directly on these public banking schemas.*

---

## 6. One-Page Project Synopsis

### Problem
Banking credit teams face fragmented loan reporting when raw origination files contain missing incomes, extreme loan amount outliers, and inconsistent status labels, causing default counts to disagree across Python, SQL, and BI tools.

### Objectives
- Clean and audit raw loan and borrower CSVs in Python without silently dropping valid records.
- Model a star-schema warehouse in SQLite and Oracle SQL with risk-band queries and analytical views.
- Reconcile default counts (`5,000` loans / `737` defaults) across all tools and build interactive Power BI, Excel, and Streamlit visuals.

### Scope
- **In Scope:** Borrower and loan data ingestion (`2023–2025`), feature/range checks, star-schema modeling, Oracle & SQLite scripts, KPI & PNG reporting, Jupyter notebook, Streamlit app, Power BI DAX/layout guide, Excel summary, and automated reconciliation tests.
- **Out of Scope:** Real-time production API deployment, live core-banking integration, or predictive ML credit-scoring deployment in production.

### Data Source & Tools
- **Data Source:** Reproducible synthetic banking portfolio (`4,225` raw borrower rows, `5,045` raw loan rows; `SEED=42`) benchmarked against public LendingClub/SBA schemas.
- **Tools:** Python (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`), SQLite & Oracle SQL (DDL, load, queries, views), Power BI Desktop, Microsoft Excel (Power Query & Pivot Tables), Streamlit.

### Deliverables
Problem statement & KPI definitions, SRS, Data Dictionary, ER/Star-Schema diagram, Python cleaning script & notebook, Data-Quality log, Oracle & SQLite SQL scripts, KPI JSON & PNG charts, Streamlit dashboard, Power BI & Excel guides, automated pipeline tests, and Final Report.

### 6-Week Execution Plan
| Week | Milestone | Key Outputs |
| :--- | :--- | :--- |
| **Week 1** | Problem definition, KPIs, SRS & data design | Problem statement, KPI rules, SRS, raw data schema |
| **Week 2** | Raw data profiling & Python cleaning pipeline | `generate_data.py`, `clean_data.py`, `data_quality_log.csv` |
| **Week 3** | Star schema & SQL implementation | `sql/schema.sql`, `sql/queries.sql`, `sql/oracle/*.sql`, `run_sql.py` |
| **Week 4** | KPI computation, charts & notebook | `compute_kpis.py`, `kpis.json`, 4 PNGs, `.ipynb` notebook |
| **Week 5** | Dashboards & cross-tool reconciliation | `streamlit_app.py`, Power BI DAX & 3-page layout, Excel workbook |
| **Week 6** | Automated testing, audit & final report | `test_pipeline.py`, `test_results.csv`, `final_report.md`, `README.md` |

### Expected Outcome
A verified, fully reconciled credit risk analytics package with documented risk bands (`Low` to `High Risk`), 3+ interactive drill-downs, and 100% consistent default metrics across Python, SQL, Excel, and Power BI.

---

## 7. Software Requirements Specification (SRS)

### 7.1 Introduction
This SRS defines functional, non-functional, data, and acceptance requirements for the **Loan Default Analysis and Risk Dashboard** analytics pipeline.

### 7.2 Overall Description
- **Users:** Credit Risk Analysts, Underwriting Managers, Portfolio/Finance Auditors, and Data Engineering Reviewers.
- **Assumptions:** `Charged Off` represents realized loan default (`is_default = 1`); policy loan limits range from `$1,000` to `$40,000`; missing incomes are imputed deterministically rather than dropped.
- **Constraints:** Pipeline must run reproducibly offline using standard Python (`pandas`, `numpy`, `sqlite3`, `matplotlib`, `seaborn`) and portable ANSI/Oracle SQL scripts.

### 7.3 Functional Requirements
| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | Generate or ingest raw borrower and loan CSVs with reproducible seed (`SEED=42`). | High |
| **FR2** | Clean missing/invalid income, extreme loan amounts, inconsistent status codes, mixed dates, and duplicates while logging every fix in `reports/data_quality_log.csv`. | High |
| **FR3** | Derive `income_band`, `risk_score`, and 4-tier `risk_band` (`Low`, `Moderate`, `Elevated`, `High Risk`) deterministically. | High |
| **FR4** | Build star-schema CSVs (`fact_loans` + 4 `dim_*` tables) and load them into SQLite and Oracle DDL schemas with PK/FK/CHECK constraints. | High |
| **FR5** | Execute 7 analytical SQL queries (including `JOIN`, `GROUP BY`, `CASE`, and `LAG`) and export query outputs as CSVs. | High |
| **FR6** | Compute portfolio KPIs (`reports/kpis.json`), 4 PNG charts, a documented Jupyter notebook, and a filterable Streamlit dashboard. | Medium |
| **FR7** | Run automated tests verifying key uniqueness, zero nulls, valid ranges, referential integrity, and Python-to-SQL total reconciliation (`reports/test_results.csv`). | High |

### 7.4 Non-Functional Requirements
| ID | Requirement | How Measured |
| :--- | :--- | :--- |
| **NFR1** | **Reproducibility:** Repeated runs produce identical row counts and KPIs. | Run `generate_data.py` + `clean_data.py` twice and verify `kpis.json` hash/values match. |
| **NFR2** | **Data Completeness:** Zero silent row drops during cleaning. | Compare deduplicated raw unique IDs (`4,200` borrowers, `5,000` loans) against clean table row counts. |
| **NFR3** | **Cross-Tool Accuracy:** Zero discrepancy between Python, SQL, and BI totals. | `tests/test_pipeline.py` asserts exact equality (`T4_python_equals_sql_totals`, `T6_segment_default_reconciliation`). |
| **NFR4** | **Performance:** End-to-end Python + SQLite pipeline executes rapidly. | Total script execution time < 30 seconds on local workstation. |
| **NFR5** | **Auditability & Readability:** Every cleaning rule, assumption, and DAX formula is documented. | Presence of `data_quality_log.csv`, inline SQL/Python comments, and accessible chart labels. |

### 7.5 Data Requirements
- Required clean tables: `dim_borrower.csv` (`4,200` rows), `dim_loan_product.csv` (`190` rows), `dim_risk_band.csv` (`4` rows), `dim_date.csv` (`1,096` rows), `fact_loans.csv` (`5,000` rows).
- Strict domain constraints: `annual_income > 0`, `loan_amount BETWEEN 1000 AND 40000`, `interest_rate BETWEEN 4.0 AND 35.0`, `dti BETWEEN 0.0 AND 50.0`, `loan_status IN ('Fully Paid', 'Charged Off', 'Current', 'Late')`.

### 7.6 Acceptance Criteria
1. All 6 automated checks in `tests/test_pipeline.py` report `PASS`.
2. Default rates by grade (`A`–`G`), income band, purpose, and risk band match identically between `reports/kpis.json` and `reports/sql_outputs/*.csv`.
3. Power BI & Streamlit designs document at least 3 drill-down hierarchies and interactive slicers.
