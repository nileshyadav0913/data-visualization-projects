-- Oracle 19c/21c Business & Risk-Band Queries
-- Covers reconciliation, grade/income/purpose default rates, risk bands, LAG trend, and drill-downs.

-- Q1: Overall Portfolio Reconciliation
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
    ROUND(SUM(CASE WHEN is_default = 1 THEN loan_amount ELSE 0 END), 2) AS defaulted_principal
FROM fact_loans;

-- Q2: Default Rate by Credit Grade
SELECT
    p.grade,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(f.interest_rate), 2) AS avg_interest_rate_pct,
    ROUND(AVG(f.loan_amount), 2) AS avg_loan_amount,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount
FROM fact_loans f
JOIN dim_loan_product p ON f.product_key = p.product_key
GROUP BY p.grade
ORDER BY p.grade;

-- Q3: Default Rate by Borrower Income Band
SELECT
    b.income_band,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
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

-- Q4: Default Rate by Loan Purpose
SELECT
    p.purpose,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    ROUND(SUM(CASE WHEN f.is_default = 1 THEN f.loan_amount ELSE 0 END), 2) AS defaulted_principal
FROM fact_loans f
JOIN dim_loan_product p ON f.product_key = p.product_key
GROUP BY p.purpose
ORDER BY default_rate_pct DESC, loan_count DESC;

-- Q5: Risk-Band Segmentation & Portfolio Exposure
SELECT
    r.risk_tier_order,
    r.risk_band,
    r.score_rule,
    COUNT(*) AS loan_count,
    ROUND(100 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS portfolio_share_pct,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(f.risk_score), 2) AS avg_risk_score,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    CASE
        WHEN ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) >= 25.0 THEN 'Critical Monitoring'
        WHEN ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) >= 15.0 THEN 'Enhanced Underwriting'
        ELSE 'Normal Appetite'
    END AS portfolio_action_flag
FROM fact_loans f
JOIN dim_risk_band r ON f.risk_band_key = r.risk_band_key
GROUP BY r.risk_tier_order, r.risk_band, r.score_rule
ORDER BY r.risk_tier_order;

-- Q6: Monthly Default Rate Trend with LAG Window Function
WITH monthly_stats AS (
    SELECT
        d.year_month,
        COUNT(*) AS loan_count,
        SUM(f.is_default) AS default_count,
        ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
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

-- Q7: Region x Income Band Risk Matrix
SELECT
    b.region,
    b.income_band,
    COUNT(*) AS loan_count,
    SUM(f.is_default) AS default_count,
    ROUND(100 * SUM(f.is_default) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(SUM(f.loan_amount), 2) AS total_funded_amount,
    CASE
        WHEN 100 * SUM(f.is_default) / NULLIF(COUNT(*), 0) >= 20.0 THEN 'High Risk Segment'
        WHEN 100 * SUM(f.is_default) / NULLIF(COUNT(*), 0) >= 12.0 THEN 'Watchlist'
        ELSE 'Low Risk Segment'
    END AS segment_alert
FROM fact_loans f
JOIN dim_borrower b ON f.borrower_key = b.borrower_key
GROUP BY b.region, b.income_band
ORDER BY b.region, default_rate_pct DESC;
