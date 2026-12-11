USE BankLoanDW;
GO

CREATE OR ALTER VIEW dbo.vw_loan_underwriting AS
SELECT 
    l.id AS loan_id,
    l.member_id,
    l.issue_date,
    FORMAT(l.issue_date, 'yyyy-MM') AS issue_year_month,
    l.address_state,
    l.home_ownership,
    l.purpose,
    l.grade,
    l.sub_grade,
    l.verification_status,
    l.loan_status,
    CASE 
        WHEN l.loan_status = 'Charged Off' THEN 'Bad Loan'
        ELSE 'Good Loan'
    END AS loan_category,
    CASE 
        WHEN l.loan_status IN ('Fully Paid', 'Charged Off') THEN 1
        ELSE 0
    END AS is_matured_loan,
    CASE 
        WHEN l.loan_status = 'Charged Off' THEN 1
        ELSE 0
    END AS is_default,
    -- Clean numeric term (36 or 60)
    CAST(LTRIM(RTRIM(REPLACE(l.term, 'months', ''))) AS INT) AS term_months,
    -- Clean numeric employment length (0 to 10)
    CASE 
        WHEN l.emp_length LIKE '%< 1%' THEN 0
        WHEN l.emp_length LIKE '%10+%' THEN 10
        ELSE TRY_CAST(LEFT(LTRIM(l.emp_length), 2) AS INT)
    END AS emp_length_years,
    CASE 
        WHEN l.emp_title IS NULL OR LTRIM(RTRIM(l.emp_title)) = '' THEN 0
        ELSE 1
    END AS has_emp_title,
    COALESCE(NULLIF(LTRIM(RTRIM(l.emp_title)), ''), 'Not Provided') AS emp_title_clean,
    l.annual_income,
    l.dti,
    l.int_rate,
    l.installment,
    l.loan_amount,
    l.total_acc,
    l.total_payment,
    (l.total_payment - l.loan_amount) AS net_profit_loss,
    -- Banking underwriting ratios
    CAST((l.installment * 12.0) / NULLIF(l.annual_income, 0) AS DECIMAL(6,4)) AS payment_to_income_ratio,
    CAST(l.loan_amount / NULLIF(l.annual_income, 0) AS DECIMAL(6,4)) AS loan_to_income_ratio,
    -- Risk Tiers based on DTI
    CASE 
        WHEN l.dti < 0.10 THEN 'Low DTI (<10%)'
        WHEN l.dti < 0.20 THEN 'Moderate DTI (10-20%)'
        ELSE 'High DTI (20%+)'
    END AS dti_risk_tier,
    -- External US Macro Enrichment
    m.fed_funds_rate_pct,
    m.us_cpi_yoy_pct,
    m.us_unemployment_pct
FROM dbo.raw_financial_loans l
LEFT JOIN dbo.us_macro_2021 m
    ON FORMAT(l.issue_date, 'yyyy-MM') = m.issue_year_month;
GO

-- Verify Good Loan vs Bad Loan summary
SELECT 
    loan_category,
    COUNT(*) AS total_loans,
    CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER() AS DECIMAL(5,2)) AS pct_loans,
    SUM(loan_amount) AS total_funded,
    SUM(total_payment) AS total_collected,
    SUM(net_profit_loss) AS net_portfolio_pnl
FROM dbo.vw_loan_underwriting
GROUP BY loan_category;
GO
