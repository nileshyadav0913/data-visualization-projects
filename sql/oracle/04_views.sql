-- Oracle Analytical Views for BI Reporting and Reconciliation

CREATE OR REPLACE VIEW vw_loan_portfolio_summary AS
SELECT
    f.loan_id,
    f.issue_date,
    d.year,
    d.quarter,
    d.month_num,
    d.year_month,
    b.borrower_id,
    b.region,
    b.state_code,
    b.home_ownership,
    b.annual_income,
    b.income_band,
    b.income_imputed_flag,
    p.grade,
    p.sub_grade,
    p.purpose,
    p.term_months,
    r.risk_band,
    r.risk_tier_order,
    f.risk_score,
    f.loan_amount,
    f.interest_rate,
    f.dti,
    f.installment,
    f.total_payment,
    f.amount_outlier_flag,
    f.loan_status,
    f.is_default
FROM fact_loans f
JOIN dim_borrower b     ON f.borrower_key  = b.borrower_key
JOIN dim_loan_product p ON f.product_key   = p.product_key
JOIN dim_risk_band r    ON f.risk_band_key = r.risk_band_key
JOIN dim_date d         ON f.date_key      = d.date_key;

CREATE OR REPLACE VIEW vw_risk_band_performance AS
SELECT
    r.risk_tier_order,
    r.risk_band,
    r.score_rule,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    ROUND(SUM(CASE WHEN f.is_default = 1 THEN f.loan_amount ELSE 0 END), 2) AS defaulted_principal,
    ROUND(AVG(f.interest_rate), 2) AS avg_interest_rate_pct
FROM fact_loans f
JOIN dim_risk_band r ON f.risk_band_key = r.risk_band_key
GROUP BY r.risk_tier_order, r.risk_band, r.score_rule;

CREATE OR REPLACE VIEW vw_grade_income_matrix AS
SELECT
    p.grade,
    b.income_band,
    p.purpose,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount
FROM fact_loans f
JOIN dim_loan_product p ON f.product_key  = p.product_key
JOIN dim_borrower b     ON f.borrower_key = b.borrower_key
GROUP BY p.grade, b.income_band, p.purpose;

CREATE OR REPLACE VIEW vw_monthly_default_trend AS
SELECT
    d.year,
    d.quarter,
    d.year_month,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS funded_amount,
    ROUND(SUM(CASE WHEN f.is_default = 1 THEN f.loan_amount ELSE 0 END), 2) AS defaulted_principal
FROM fact_loans f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.quarter, d.year_month;
