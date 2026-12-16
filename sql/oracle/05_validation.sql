-- Oracle 19c/21c Constraint, Integrity & Cross-Tool Reconciliation Script
-- Run this after 01_ddl.sql, 02_load.sql, and 04_views.sql.

-- 1. Verify all Primary Key, Unique, Foreign Key, and CHECK constraints are ENABLED & VALIDATED
SELECT
    table_name,
    constraint_name,
    CASE constraint_type
        WHEN 'P' THEN 'PRIMARY KEY'
        WHEN 'R' THEN 'FOREIGN KEY'
        WHEN 'U' THEN 'UNIQUE'
        WHEN 'C' THEN 'CHECK / NOT NULL'
        ELSE constraint_type
    END AS constraint_kind,
    status,
    validated
FROM user_constraints
WHERE table_name IN ('DIM_BORROWER', 'DIM_LOAN_PRODUCT', 'DIM_RISK_BAND', 'DIM_DATE', 'FACT_LOANS')
ORDER BY table_name, constraint_type, constraint_name;

-- 2. Verify zero duplicate primary keys
SELECT 'dim_borrower'     AS table_name, COUNT(*) - COUNT(DISTINCT borrower_key)  AS duplicate_pks FROM dim_borrower     UNION ALL
SELECT 'dim_loan_product' AS table_name, COUNT(*) - COUNT(DISTINCT product_key)   AS duplicate_pks FROM dim_loan_product UNION ALL
SELECT 'dim_risk_band'    AS table_name, COUNT(*) - COUNT(DISTINCT risk_band_key) AS duplicate_pks FROM dim_risk_band    UNION ALL
SELECT 'dim_date'         AS table_name, COUNT(*) - COUNT(DISTINCT date_key)      AS duplicate_pks FROM dim_date         UNION ALL
SELECT 'fact_loans'       AS table_name, COUNT(*) - COUNT(DISTINCT loan_id)       AS duplicate_pks FROM fact_loans;

-- 3. Verify zero orphan foreign keys
SELECT
    SUM(CASE WHEN b.borrower_key  IS NULL THEN 1 ELSE 0 END) AS orphan_borrowers,
    SUM(CASE WHEN p.product_key   IS NULL THEN 1 ELSE 0 END) AS orphan_products,
    SUM(CASE WHEN r.risk_band_key IS NULL THEN 1 ELSE 0 END) AS orphan_risk_bands,
    SUM(CASE WHEN d.date_key      IS NULL THEN 1 ELSE 0 END) AS orphan_dates
FROM fact_loans f
LEFT JOIN dim_borrower     b ON f.borrower_key  = b.borrower_key
LEFT JOIN dim_loan_product p ON f.product_key   = p.product_key
LEFT JOIN dim_risk_band    r ON f.risk_band_key = r.risk_band_key
LEFT JOIN dim_date         d ON f.date_key      = d.date_key;

-- 4. Reconcile Oracle headline totals against verified Python & SQLite outputs
-- Expected:
--   total_loans = 5000, total_defaults = 737, overall_default_rate_pct = 14.74,
--   completed_loans = 4515, completed_default_rate_pct = 16.32,
--   total_funded_amount = 81160149.00, defaulted_principal = 11631600.00
SELECT
    COUNT(*) AS total_loans,
    SUM(is_default) AS total_defaults,
    ROUND(100 * SUM(is_default) / NULLIF(COUNT(*), 0), 2) AS overall_default_rate_pct,
    SUM(CASE WHEN loan_status IN ('Fully Paid', 'Charged Off') THEN 1 ELSE 0 END) AS completed_loans,
    ROUND(
        100 * SUM(is_default) /
        NULLIF(SUM(CASE WHEN loan_status IN ('Fully Paid', 'Charged Off') THEN 1 ELSE 0 END), 0),
        2
    ) AS completed_default_rate_pct,
    ROUND(SUM(loan_amount), 2) AS total_funded_amount,
    ROUND(SUM(CASE WHEN is_default = 1 THEN loan_amount ELSE 0 END), 2) AS defaulted_principal,
    CASE
        WHEN COUNT(*) = 5000
         AND SUM(is_default) = 737
         AND ROUND(SUM(loan_amount), 2) = 81160149.00
         AND ROUND(SUM(CASE WHEN is_default = 1 THEN loan_amount ELSE 0 END), 2) = 11631600.00
        THEN 'PASS - MATCHED PYTHON & SQLITE'
        ELSE 'FAIL - MISMATCH'
    END AS reconciliation_status
FROM fact_loans;

-- 5. Verify Oracle Views return expected row counts
SELECT 'vw_loan_portfolio_summary' AS view_name, COUNT(*) AS row_count FROM vw_loan_portfolio_summary UNION ALL
SELECT 'vw_risk_band_performance'  AS view_name, COUNT(*) AS row_count FROM vw_risk_band_performance  UNION ALL
SELECT 'vw_grade_income_matrix'    AS view_name, COUNT(*) AS row_count FROM vw_grade_income_matrix    UNION ALL
SELECT 'vw_monthly_default_trend'  AS view_name, COUNT(*) AS row_count FROM vw_monthly_default_trend;
