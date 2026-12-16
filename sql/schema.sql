-- Star Schema DDL for Loan Default Analysis & Risk Dashboard (SQLite)
-- Oracle equivalents are provided in sql/oracle/01_ddl.sql.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_loans;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_risk_band;
DROP TABLE IF EXISTS dim_loan_product;
DROP TABLE IF EXISTS dim_borrower;

CREATE TABLE dim_borrower (
    borrower_key        INTEGER PRIMARY KEY,
    borrower_id         TEXT NOT NULL UNIQUE,
    annual_income       REAL NOT NULL CHECK (annual_income > 0),
    home_ownership      TEXT NOT NULL CHECK (home_ownership IN ('RENT', 'MORTGAGE', 'OWN')),
    emp_length_years    INTEGER NOT NULL CHECK (emp_length_years BETWEEN 0 AND 50),
    region              TEXT NOT NULL CHECK (region IN ('North', 'South', 'East', 'West', 'Central')),
    state_code          TEXT NOT NULL,
    income_imputed_flag INTEGER NOT NULL CHECK (income_imputed_flag IN (0, 1)),
    income_band         TEXT NOT NULL CHECK (
        income_band IN (
            'Low (<40k)',
            'Lower-Middle (40k-75k)',
            'Upper-Middle (75k-120k)',
            'High (>=120k)'
        )
    )
);

CREATE TABLE dim_loan_product (
    product_key INTEGER PRIMARY KEY,
    grade       TEXT NOT NULL CHECK (grade IN ('A', 'B', 'C', 'D', 'E', 'F', 'G')),
    sub_grade   TEXT NOT NULL,
    purpose     TEXT NOT NULL CHECK (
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
    term_months INTEGER NOT NULL CHECK (term_months IN (36, 60)),
    UNIQUE (grade, sub_grade, purpose, term_months)
);

CREATE TABLE dim_risk_band (
    risk_band_key      INTEGER PRIMARY KEY,
    risk_band          TEXT NOT NULL UNIQUE CHECK (
        risk_band IN ('Low Risk', 'Moderate Risk', 'Elevated Risk', 'High Risk')
    ),
    risk_tier_order    INTEGER NOT NULL CHECK (risk_tier_order BETWEEN 1 AND 4),
    score_rule         TEXT NOT NULL,
    recommended_action TEXT NOT NULL
);

CREATE TABLE dim_date (
    date_key   INTEGER PRIMARY KEY,
    full_date  TEXT NOT NULL UNIQUE,
    year       INTEGER NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    quarter    TEXT NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    month_num  INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name TEXT NOT NULL,
    year_month TEXT NOT NULL
);

CREATE TABLE fact_loans (
    loan_id             TEXT PRIMARY KEY,
    borrower_key        INTEGER NOT NULL,
    product_key         INTEGER NOT NULL,
    risk_band_key       INTEGER NOT NULL,
    date_key            INTEGER NOT NULL,
    issue_date          TEXT NOT NULL,
    loan_amount         REAL NOT NULL CHECK (loan_amount BETWEEN 1000 AND 40000),
    interest_rate       REAL NOT NULL CHECK (interest_rate BETWEEN 4.0 AND 35.0),
    dti                 REAL NOT NULL CHECK (dti BETWEEN 0.0 AND 50.0),
    installment         REAL NOT NULL CHECK (installment > 0),
    total_payment       REAL NOT NULL CHECK (total_payment >= 0),
    risk_score          INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    amount_outlier_flag INTEGER NOT NULL CHECK (amount_outlier_flag IN (0, 1)),
    loan_status         TEXT NOT NULL CHECK (
        loan_status IN ('Fully Paid', 'Charged Off', 'Current', 'Late')
    ),
    is_default          INTEGER NOT NULL CHECK (is_default IN (0, 1)),
    FOREIGN KEY (borrower_key) REFERENCES dim_borrower (borrower_key),
    FOREIGN KEY (product_key) REFERENCES dim_loan_product (product_key),
    FOREIGN KEY (risk_band_key) REFERENCES dim_risk_band (risk_band_key),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE INDEX idx_fact_borrower ON fact_loans (borrower_key);
CREATE INDEX idx_fact_product ON fact_loans (product_key);
CREATE INDEX idx_fact_risk_band ON fact_loans (risk_band_key);
CREATE INDEX idx_fact_date ON fact_loans (date_key);
