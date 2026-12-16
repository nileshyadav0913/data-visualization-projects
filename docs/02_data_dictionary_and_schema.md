# Data Dictionary & Star-Schema ER Design

## 1. Data Dictionary (Excel-Ready Table)
Copy and paste the table below directly into Excel (`Data_Dictionary` sheet):

| Table | Column | Type | Description | Example / Rule |
| :--- | :--- | :--- | :--- | :--- |
| raw_borrowers | borrower_id | VARCHAR(20) | Unique borrower identifier (contains 25 injected duplicates in raw) | `BRW-00001`; must be deduplicated on first occurrence |
| raw_borrowers | annual_income | DECIMAL(12,2) | Stated annual borrower income in USD (contains 210 NaN, 25 <=0) | `92535.40`; must be > 0 after cleaning |
| raw_borrowers | home_ownership | VARCHAR(15) | Housing tenure status (contains messy casing and `OTHER`) | `RENT`, `MORTGAGE`, `OWN` |
| raw_borrowers | emp_length_years | INTEGER | Borrower employment length in years | `2`; range `0` to `15` |
| raw_borrowers | region | VARCHAR(20) | Geographic portfolio region | `North`, `South`, `East`, `West`, `Central` |
| raw_borrowers | state_code | CHAR(2) | Two-letter US state code within region | `AZ`, `FL`, `CA` |
| raw_loans | loan_id | VARCHAR(20) | Unique loan contract ID (contains 45 injected duplicates in raw) | `LN-100001`; deduplicated keeping first row |
| raw_loans | borrower_id | VARCHAR(20) | Foreign reference to borrower record | `BRW-03089` |
| raw_loans | issue_date | VARCHAR(20) | Origination date (mixed `YYYY-MM-DD`, `YYYY/MM/DD`, `DD-MM-YYYY`) | `2023-08-09`; standardized to ISO `YYYY-MM-DD` |
| raw_loans | grade | VARCHAR(5) | Assigned credit grade (`A` lowest risk to `G` highest risk) | `C`; trimmed & uppercased |
| raw_loans | sub_grade | VARCHAR(5) | Granular credit sub-grade (`A1`–`G2`) | `C1`; used for drill-down |
| raw_loans | purpose | VARCHAR(35) | Stated borrowing purpose (contains spaces/mixed case in raw) | `debt_consolidation`, `small_business`, `medical` |
| raw_loans | term_months | INTEGER | Loan repayment term in months | `36` or `60` |
| raw_loans | loan_amount | DECIMAL(12,2) | Requested/funded principal (raw has negative, zero, and >$50k outliers) | `12400.00`; policy range `$1,000`–`$40,000` |
| raw_loans | interest_rate | DECIMAL(5,2) | Annual interest rate percentage | `13.43`; valid range `4.00%`–`35.00%` |
| raw_loans | dti | DECIMAL(5,2) | Debt-to-income ratio percentage | `26.10`; valid range `0.00%`–`50.00%` |
| raw_loans | installment | DECIMAL(10,2) | Scheduled monthly payment in USD | `420.38`; recomputed if amount/rate adjusted |
| raw_loans | total_payment | DECIMAL(12,2) | Cumulative payment collected to date in USD | `4827.24`; `>= 0` |
| raw_loans | loan_status | VARCHAR(30) | Raw servicing status (`default`, `CO`, `FP`, `PAID`, `Curr`, etc.) | Standardized to `Fully Paid`, `Charged Off`, `Current`, `Late` |
| dim_borrower | borrower_key | INTEGER (PK) | Surrogate primary key for borrower dimension | `1`..`4200` |
| dim_borrower | income_imputed_flag | INTEGER | Audit flag (`1` if missing/<=0 income was imputed, else `0`) | `0` or `1` |
| dim_borrower | income_band | VARCHAR(30) | Derived income tier | `Low (<40k)`, `Lower-Middle (40k-75k)`, `Upper-Middle (75k-120k)`, `High (>=120k)` |
| dim_loan_product | product_key | INTEGER (PK) | Surrogate primary key for `(grade, sub_grade, purpose, term_months)` | `1`..`190` |
| dim_risk_band | risk_band_key | INTEGER (PK) | Surrogate key (`1`–`4`) for composite risk tier | `1=Low Risk` .. `4=High Risk` |
| dim_risk_band | risk_band | VARCHAR(20) | Risk tier label | `Low Risk`, `Moderate Risk`, `Elevated Risk`, `High Risk` |
| dim_risk_band | score_rule | VARCHAR(100) | Score threshold definition | `Composite Risk Score >= 68` |
| dim_date | date_key | INTEGER (PK) | Integer date key `YYYYMMDD` | `20230809` |
| dim_date | year_month | VARCHAR(7) | Year-month label for trend aggregation | `2023-08` |
| fact_loans | loan_id | VARCHAR(20) (PK) | Degenerate unique loan identifier | `LN-100001` |
| fact_loans | borrower_key | INTEGER (FK) | References `dim_borrower(borrower_key)` | `3089` |
| fact_loans | product_key | INTEGER (FK) | References `dim_loan_product(product_key)` | `48` |
| fact_loans | risk_band_key | INTEGER (FK) | References `dim_risk_band(risk_band_key)` | `3` |
| fact_loans | date_key | INTEGER (FK) | References `dim_date(date_key)` | `20230809` |
| fact_loans | risk_score | INTEGER | Composite risk score (`0`–`100`) | `54` |
| fact_loans | amount_outlier_flag | INTEGER | Audit flag (`1` if extreme/zero/negative loan_amount was fixed) | `0` or `1` |
| fact_loans | is_default | INTEGER | Binary default indicator (`1` iff `loan_status = 'Charged Off'`) | `0` or `1` |

---

## 2. Star-Schema ER Diagram

```mermaid
erDiagram
    dim_borrower {
        int borrower_key PK
        string borrower_id UK
        float annual_income
        string income_band
        int income_imputed_flag
        string home_ownership
        int emp_length_years
        string region
        string state_code
    }
    dim_loan_product {
        int product_key PK
        string grade
        string sub_grade
        string purpose
        int term_months
    }
    dim_risk_band {
        int risk_band_key PK
        string risk_band UK
        int risk_tier_order
        string score_rule
        string recommended_action
    }
    dim_date {
        int date_key PK
        date full_date UK
        int year
        string quarter
        int month_num
        string month_name
        string year_month
    }
    fact_loans {
        string loan_id PK
        int borrower_key FK
        int product_key FK
        int risk_band_key FK
        int date_key FK
        date issue_date
        float loan_amount
        float interest_rate
        float dti
        float installment
        float total_payment
        int risk_score
        int amount_outlier_flag
        string loan_status
        int is_default
    }

    dim_borrower ||--o{ fact_loans : "takes (1:N)"
    dim_loan_product ||--o{ fact_loans : "classifies (1:N)"
    dim_risk_band ||--o{ fact_loans : "assigns (1:N)"
    dim_date ||--o{ fact_loans : "originated_on (1:N)"
```

### How to Draw This in draw.io (diagrams.net)
1. Open draw.io and enable the **Entity Relation** shape library.
2. Place `fact_loans` in the **center** using a blue header (`#1E3A8A`) with `loan_id (PK)` and the four foreign keys (`borrower_key`, `product_key`, `risk_band_key`, `date_key`) at the top.
3. Place the four dimension tables symmetrically around `fact_loans` (`dim_borrower` top-left, `dim_loan_product` top-right, `dim_risk_band` bottom-left, `dim_date` bottom-right).
4. Connect each dimension's `PK` to `fact_loans`'s matching `FK` using **1-to-Many Crow's Foot** connectors (`1` on dimension side, `0..N` crow's foot on `fact_loans` side).

---

## 3. SQLite vs. Oracle DDL Differences
| Feature | SQLite (`sql/schema.sql`) | Oracle (`sql/oracle/01_ddl.sql`) |
| :--- | :--- | :--- |
| **Data Types** | `INTEGER`, `REAL`, `TEXT` | `NUMBER(p,s)`, `VARCHAR2(n)`, `CHAR(n)`, `DATE` |
| **Drop Syntax** | `DROP TABLE IF EXISTS tbl;` | PL/SQL `BEGIN EXECUTE IMMEDIATE 'DROP TABLE ... CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;` |
| **Date Handling** | ISO `TEXT` `'YYYY-MM-DD'` | Native `DATE` converted via `TO_DATE(col, 'YYYY-MM-DD')` |
| **Division Precision** | Integer division unless multiplied by `100.0` | Floating division natively; always wrap denominator in `NULLIF(..., 0)` |
| **Foreign Keys** | Requires `PRAGMA foreign_keys = ON;` per connection | Enforced automatically by default |
