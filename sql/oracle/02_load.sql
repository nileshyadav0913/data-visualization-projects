-- Oracle 19c/21c Data Load Script (Idempotent External Table Loader + Static Seed)
-- Prerequisites:
--   1. Create Oracle DIRECTORY pointing to your local data/clean folder:
--      CREATE OR REPLACE DIRECTORY LOAN_CLEAN_DIR AS 'C:\Users\nilesh yadav\Desktop\defualt risk detector\data\clean';
--      GRANT READ, WRITE ON DIRECTORY LOAN_CLEAN_DIR TO YOUR_SCHEMA;
--   2. Run 01_ddl.sql first, then execute this script in SQL*Plus or SQL Developer (F5 / Run Script).
--   Note: If running on Linux Oracle against Windows-generated CRLF CSVs, change
--         RECORDS DELIMITED BY NEWLINE to RECORDS DELIMITED BY 0x'0D0A'.

-- Clean existing target rows in FK-safe order so re-runs are idempotent
DELETE FROM fact_loans;
DELETE FROM dim_date;
DELETE FROM dim_risk_band;
DELETE FROM dim_loan_product;
DELETE FROM dim_borrower;
COMMIT;

-- Drop staging external tables if they already exist (ORA-00942 safe)
BEGIN EXECUTE IMMEDIATE 'DROP TABLE ext_dim_borrower';     EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE ext_dim_loan_product'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE ext_dim_date';         EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE ext_fact_loans';       EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- Seed static 4-row dim_risk_band directly
INSERT INTO dim_risk_band (risk_band_key, risk_band, risk_tier_order, score_rule, recommended_action)
VALUES (1, 'Low Risk', 1, 'Composite Risk Score < 28', 'Standard automated approval & prime pricing');

INSERT INTO dim_risk_band (risk_band_key, risk_band, risk_tier_order, score_rule, recommended_action)
VALUES (2, 'Moderate Risk', 2, 'Composite Risk Score 28-47', 'Standard underwriting & routine portfolio tracking');

INSERT INTO dim_risk_band (risk_band_key, risk_band, risk_tier_order, score_rule, recommended_action)
VALUES (3, 'Elevated Risk', 3, 'Composite Risk Score 48-67', 'Income verification & DTI stress-check required');

INSERT INTO dim_risk_band (risk_band_key, risk_band, risk_tier_order, score_rule, recommended_action)
VALUES (4, 'High Risk', 4, 'Composite Risk Score >= 68', 'Senior credit review, lower exposure limit, or decline');

COMMIT;

-- External staging table: dim_borrower.csv
CREATE TABLE ext_dim_borrower (
    borrower_key        NUMBER(10),
    borrower_id         VARCHAR2(20),
    annual_income       NUMBER(12, 2),
    home_ownership      VARCHAR2(15),
    emp_length_years    NUMBER(3),
    region              VARCHAR2(20),
    state_code          CHAR(2),
    income_imputed_flag NUMBER(1),
    income_band         VARCHAR2(30)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY LOAN_CLEAN_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        NOBADFILE NOLOGFILE NODISCARDFILE
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LDRTRIM
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_borrower.csv')
)
REJECT LIMIT 0;

INSERT INTO dim_borrower (
    borrower_key, borrower_id, annual_income, home_ownership,
    emp_length_years, region, state_code, income_imputed_flag, income_band
)
SELECT
    borrower_key, borrower_id, annual_income, home_ownership,
    emp_length_years, region, state_code, income_imputed_flag, income_band
FROM ext_dim_borrower;

-- External staging table: dim_loan_product.csv
CREATE TABLE ext_dim_loan_product (
    product_key NUMBER(10),
    grade       CHAR(1),
    sub_grade   VARCHAR2(4),
    purpose     VARCHAR2(30),
    term_months NUMBER(2)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY LOAN_CLEAN_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        NOBADFILE NOLOGFILE NODISCARDFILE
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LDRTRIM
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_loan_product.csv')
)
REJECT LIMIT 0;

INSERT INTO dim_loan_product (product_key, grade, sub_grade, purpose, term_months)
SELECT product_key, grade, sub_grade, purpose, term_months
FROM ext_dim_loan_product;

-- External staging table: dim_date.csv
CREATE TABLE ext_dim_date (
    date_key   NUMBER(8),
    full_date  VARCHAR2(10),
    year       NUMBER(4),
    quarter    VARCHAR2(2),
    month_num  NUMBER(2),
    month_name VARCHAR2(10),
    year_month VARCHAR2(7)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY LOAN_CLEAN_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        NOBADFILE NOLOGFILE NODISCARDFILE
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LDRTRIM
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_date.csv')
)
REJECT LIMIT 0;

INSERT INTO dim_date (date_key, full_date, year, quarter, month_num, month_name, year_month)
SELECT date_key, TO_DATE(full_date, 'YYYY-MM-DD'), year, quarter, month_num, month_name, year_month
FROM ext_dim_date;

-- External staging table: fact_loans.csv
CREATE TABLE ext_fact_loans (
    loan_id             VARCHAR2(20),
    borrower_key        NUMBER(10),
    product_key         NUMBER(10),
    risk_band_key       NUMBER(2),
    date_key            NUMBER(8),
    issue_date          VARCHAR2(10),
    loan_amount         NUMBER(12, 2),
    interest_rate       NUMBER(5, 2),
    dti                 NUMBER(5, 2),
    installment         NUMBER(10, 2),
    total_payment       NUMBER(12, 2),
    risk_score          NUMBER(3),
    amount_outlier_flag NUMBER(1),
    loan_status         VARCHAR2(20),
    is_default          NUMBER(1)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY LOAN_CLEAN_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        NOBADFILE NOLOGFILE NODISCARDFILE
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LDRTRIM
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('fact_loans.csv')
)
REJECT LIMIT 0;

INSERT INTO fact_loans (
    loan_id, borrower_key, product_key, risk_band_key, date_key, issue_date,
    loan_amount, interest_rate, dti, installment, total_payment, risk_score,
    amount_outlier_flag, loan_status, is_default
)
SELECT
    loan_id, borrower_key, product_key, risk_band_key, date_key,
    TO_DATE(issue_date, 'YYYY-MM-DD'),
    loan_amount, interest_rate, dti, installment, total_payment, risk_score,
    amount_outlier_flag, loan_status, is_default
FROM ext_fact_loans;

COMMIT;

-- Row-count verification against cleaned CSVs
SELECT 'dim_borrower'     AS table_name, COUNT(*) AS row_count, 4200 AS expected_rows FROM dim_borrower     UNION ALL
SELECT 'dim_loan_product' AS table_name, COUNT(*) AS row_count,  190 AS expected_rows FROM dim_loan_product UNION ALL
SELECT 'dim_risk_band'    AS table_name, COUNT(*) AS row_count,    4 AS expected_rows FROM dim_risk_band    UNION ALL
SELECT 'dim_date'         AS table_name, COUNT(*) AS row_count, 1096 AS expected_rows FROM dim_date         UNION ALL
SELECT 'fact_loans'       AS table_name, COUNT(*) AS row_count, 5000 AS expected_rows FROM fact_loans;
