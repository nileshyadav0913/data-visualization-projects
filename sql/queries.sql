-- Business & Risk-Band Queries (SQLite)
-- Each query is named via `-- @name: <query_name>` for automated execution and CSV export.
-- Oracle SQL differences are noted inline and implemented in sql/oracle/03_queries.sql.

-- @name: q1_overall_reconciliation
-- Purpose: Reconcile total loans, defaults, default rate, and funded principal across Python/SQL/BI.
SELECT
    COUNT(*) AS total_loans,
    SUM(is_default) AS total_defaults,
    ROUND(100.0 * SUM(is_default) / COUNT(*), 2) AS overall_default_rate_pct,
    SUM(CASE WHEN loan_status IN ('Fully Paid', 'Charged Off') THEN 1 ELSE 0 END) AS completed_loans,
    ROUND(
        100.0 * SUM(is_default) /
        NULLIF(SUM(CASE WHEN loan_status IN ('Fully Paid', 'Charged Off') THEN 1 ELSE 0 END), 0),
        2
    ) AS completed_default_rate_pct,
    ROUND(SUM(loan_amount), 2) AS total_funded_amount,
    ROUND(SUM(CASE WHEN is_default = 1 THEN loan_amount ELSE 0 END), 2) AS defaulted_principal
FROM fact_loans;

-- @name: q2_default_by_grade
-- Purpose: Compare default rate, interest rate, and exposure across credit grades A-G.
-- Oracle note: Replace 100.0 * SUM(...) / COUNT(*) with ROUND(100 * SUM(...) / NULLIF(COUNT(*), 0), 2).
SELECT
    p.grade,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate_pct,
    ROUND(AVG(f.interest_rate), 2) AS avg_interest_rate_pct,
    ROUND(AVG(f.loan_amount), 2) AS avg_loan_amount,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount
FROM fact_loans f
JOIN dim_loan_product p ON f.product_key = p.product_key
GROUP BY p.grade
ORDER BY p.grade;

-- @name: q3_default_by_income_band
-- Purpose: Evaluate borrower default risk and DTI across documented income bands.
SELECT
    b.income_band,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate_pct,
    ROUND(AVG(b.annual_income), 2) AS avg_annual_income,
    ROUND(AVG(f.dti), 2) AS avg_dti_pct,
    ROUND(SUM(CASE WHEN f.is_default = 1 THEN f.loan_amount ELSE 0 END), 2) AS defaulted_principal
FROM fact_loans f
JOIN dim_borrower b ON f.borrower_key = b.borrower_key
GROUP BY b.income_band
ORDER BY
    CASE b.income_band
        WHEN 'Low (<40k)' THEN 1
        WHEN 'Lower-Middle (40k-75k)' THEN 2
        WHEN 'Upper-Middle (75k-120k)' THEN 3
        ELSE 4
    END;

-- @name: q4_default_by_purpose
-- Purpose: Rank loan purposes by default rate and defaulted principal exposure.
SELECT
    p.purpose,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    ROUND(SUM(CASE WHEN f.is_default = 1 THEN f.loan_amount ELSE 0 END), 2) AS defaulted_principal
FROM fact_loans f
JOIN dim_loan_product p ON f.product_key = p.product_key
GROUP BY p.purpose
ORDER BY default_rate_pct DESC, loan_count DESC;

-- @name: q5_risk_band_queries
-- Purpose: Validate risk-band segmentation and classify portfolio exposure concentration.
SELECT
    r.risk_tier_order,
    r.risk_band,
    r.score_rule,
    COUNT(*) AS loan_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_loans), 2) AS portfolio_share_pct,
    SUM(f.is_default) AS default_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate_pct,
    ROUND(AVG(f.risk_score), 2) AS avg_risk_score,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    CASE
        WHEN ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) >= 25.0 THEN 'Critical Monitoring'
        WHEN ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) >= 15.0 THEN 'Enhanced Underwriting'
        ELSE 'Normal Appetite'
    END AS portfolio_action_flag
FROM fact_loans f
JOIN dim_risk_band r ON f.risk_band_key = r.risk_band_key
GROUP BY r.risk_tier_order, r.risk_band, r.score_rule
ORDER BY r.risk_tier_order;

-- @name: q6_monthly_default_trend_lag
-- Purpose: Track monthly funded volume and default rate with MoM change using LAG window function.
-- Oracle note: Same ANSI SQL-2003 LAG() OVER (...) syntax applies in Oracle 12c+.
WITH monthly_stats AS (
    SELECT
        d.year_month,
        COUNT(*) AS loan_count,
        SUM(f.is_default) AS default_count,
        ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate_pct,
        ROUND(SUM(f.loan_amount), 2) AS funded_amount
    FROM fact_loans f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_month
)
SELECT
    year_month,
    loan_count,
    default_count,
    default_rate_pct,
    LAG(default_rate_pct) OVER (ORDER BY year_month) AS prev_month_default_rate_pct,
    ROUND(default_rate_pct - LAG(default_rate_pct) OVER (ORDER BY year_month), 2) AS mom_rate_change_pp,
    funded_amount,
    LAG(funded_amount) OVER (ORDER BY year_month) AS prev_month_funded_amount
FROM monthly_stats
ORDER BY year_month;

-- @name: q7_region_income_drilldown
-- Purpose: Regional x Income Band default matrix with high-risk segment alert flag.
SELECT
    b.region,
    b.income_band,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    CASE
        WHEN 100.0 * SUM(f.is_default) / COUNT(*) >= 20.0 THEN 'High Risk Segment'
        WHEN 100.0 * SUM(f.is_default) / COUNT(*) >= 12.0 THEN 'Watchlist'
        ELSE 'Low Risk Segment'
    END AS segment_alert
FROM fact_loans f
JOIN dim_borrower b ON f.borrower_key = b.borrower_key
GROUP BY b.region, b.income_band
ORDER BY b.region, default_rate_pct DESC;
