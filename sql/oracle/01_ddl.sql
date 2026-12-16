-- Oracle 19c/21c Star Schema DDL for Loan Default Analysis & Risk Dashboard
-- Differences from SQLite (sql/schema.sql):
--   1. INTEGER/REAL/TEXT replaced by NUMBER(p,s), VARCHAR2(n), CHAR(n), and DATE.
--   2. Drop statements wrapped in PL/SQL exception blocks (ORA-00942 safe).
--   3. Explicit constraint names (pk_*, fk_*, chk_*, uq_*) for Oracle data dictionary clarity.

BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_loans CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_risk_band CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_loan_product CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_borrower CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

CREATE TABLE dim_borrower (
    borrower_key        NUMBER(10)     CONSTRAINT pk_dim_borrower PRIMARY KEY,
    borrower_id         VARCHAR2(20)   NOT NULL CONSTRAINT uq_borrower_id UNIQUE,
    annual_income       NUMBER(12, 2)  NOT NULL CONSTRAINT chk_annual_income CHECK (annual_income > 0),
    home_ownership      VARCHAR2(15)   NOT NULL CONSTRAINT chk_home_ownership CHECK (home_ownership IN ('RENT', 'MORTGAGE', 'OWN')),
    emp_length_years    NUMBER(3)      NOT NULL CONSTRAINT chk_emp_length CHECK (emp_length_years BETWEEN 0 AND 50),
    region              VARCHAR2(20)   NOT NULL CONSTRAINT chk_region CHECK (region IN ('North', 'South', 'East', 'West', 'Central')),
    state_code          CHAR(2)        NOT NULL,
    income_imputed_flag NUMBER(1)      NOT NULL CONSTRAINT chk_inc_imp_flag CHECK (income_imputed_flag IN (0, 1)),
    income_band         VARCHAR2(30)   NOT NULL CONSTRAINT chk_income_band CHECK (
        income_band IN (
            'Low (<40k)',
            'Lower-Middle (40k-75k)',
            'Upper-Middle (75k-120k)',
            'High (>=120k)'
        )
    )
);

CREATE TABLE dim_loan_product (
    product_key NUMBER(10)    CONSTRAINT pk_dim_loan_product PRIMARY KEY,
    grade       CHAR(1)       NOT NULL CONSTRAINT chk_grade CHECK (grade IN ('A', 'B', 'C', 'D', 'E', 'F', 'G')),
    sub_grade   VARCHAR2(4)   NOT NULL,
    purpose     VARCHAR2(30)  NOT NULL CONSTRAINT chk_purpose CHECK (
        purpose IN (
            'debt_consolidation',
            'credit_card',
            'home_improvement',
            'small_business',
            'medical',
            'auto',
            'education'
        )
    ),
    term_months NUMBER(2)     NOT NULL CONSTRAINT chk_term_months CHECK (term_months IN (36, 60)),
    CONSTRAINT uq_loan_product UNIQUE (grade, sub_grade, purpose, term_months)
);

CREATE TABLE dim_risk_band (
    risk_band_key      NUMBER(2)     CONSTRAINT pk_dim_risk_band PRIMARY KEY,
    risk_band          VARCHAR2(20)  NOT NULL CONSTRAINT uq_risk_band UNIQUE
                                     CONSTRAINT chk_risk_band CHECK (risk_band IN ('Low Risk', 'Moderate Risk', 'Elevated Risk', 'High Risk')),
    risk_tier_order    NUMBER(1)     NOT NULL CONSTRAINT chk_tier_order CHECK (risk_tier_order BETWEEN 1 AND 4),
    score_rule         VARCHAR2(100) NOT NULL,
    recommended_action VARCHAR2(200) NOT NULL
);

CREATE TABLE dim_date (
    date_key   NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,
    full_date  DATE         NOT NULL CONSTRAINT uq_full_date UNIQUE,
    year       NUMBER(4)    NOT NULL CONSTRAINT chk_year CHECK (year BETWEEN 2000 AND 2100),
    quarter    VARCHAR2(2)  NOT NULL CONSTRAINT chk_quarter CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    month_num  NUMBER(2)    NOT NULL CONSTRAINT chk_month_num CHECK (month_num BETWEEN 1 AND 12),
    month_name VARCHAR2(10) NOT NULL,
    year_month VARCHAR2(7)  NOT NULL
);

CREATE TABLE fact_loans (
    loan_id             VARCHAR2(20)  CONSTRAINT pk_fact_loans PRIMARY KEY,
    borrower_key        NUMBER(10)    NOT NULL,
    product_key         NUMBER(10)    NOT NULL,
    risk_band_key       NUMBER(2)     NOT NULL,
    date_key            NUMBER(8)     NOT NULL,
    issue_date          DATE          NOT NULL,
    loan_amount         NUMBER(12, 2) NOT NULL CONSTRAINT chk_loan_amount CHECK (loan_amount BETWEEN 1000 AND 40000),
    interest_rate       NUMBER(5, 2)  NOT NULL CONSTRAINT chk_interest_rate CHECK (interest_rate BETWEEN 4.0 AND 35.0),
    dti                 NUMBER(5, 2)  NOT NULL CONSTRAINT chk_dti CHECK (dti BETWEEN 0.0 AND 50.0),
    installment         NUMBER(10, 2) NOT NULL CONSTRAINT chk_installment CHECK (installment > 0),
    total_payment       NUMBER(12, 2) NOT NULL CONSTRAINT chk_total_payment CHECK (total_payment >= 0),
    risk_score          NUMBER(3)     NOT NULL CONSTRAINT chk_risk_score CHECK (risk_score BETWEEN 0 AND 100),
    amount_outlier_flag NUMBER(1)     NOT NULL CONSTRAINT chk_amt_out_flag CHECK (amount_outlier_flag IN (0, 1)),
    loan_status         VARCHAR2(20)  NOT NULL CONSTRAINT chk_loan_status CHECK (
        loan_status IN ('Fully Paid', 'Charged Off', 'Current', 'Late')
    ),
    is_default          NUMBER(1)     NOT NULL CONSTRAINT chk_is_default CHECK (is_default IN (0, 1)),
    CONSTRAINT fk_fact_borrower  FOREIGN KEY (borrower_key)  REFERENCES dim_borrower (borrower_key),
    CONSTRAINT fk_fact_product   FOREIGN KEY (product_key)   REFERENCES dim_loan_product (product_key),
    CONSTRAINT fk_fact_risk_band FOREIGN KEY (risk_band_key) REFERENCES dim_risk_band (risk_band_key),
    CONSTRAINT fk_fact_date      FOREIGN KEY (date_key)      REFERENCES dim_date (date_key)
);

CREATE INDEX idx_ora_fact_borrower  ON fact_loans (borrower_key);
CREATE INDEX idx_ora_fact_product   ON fact_loans (product_key);
CREATE INDEX idx_ora_fact_risk_band ON fact_loans (risk_band_key);
CREATE INDEX idx_ora_fact_date      ON fact_loans (date_key);
