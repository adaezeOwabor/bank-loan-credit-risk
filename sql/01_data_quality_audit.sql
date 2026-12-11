USE BankLoanDW;
GO

-- Check 1: Total rows vs. unique loan IDs and unique member IDs
SELECT 
    COUNT(*) AS total_rows,
    COUNT(DISTINCT id) AS unique_loan_ids,
    COUNT(DISTINCT member_id) AS unique_borrowers
FROM dbo.raw_financial_loans;

-- Check 2: Portfolio breakdown by loan_status (Good vs. Bad vs. Unmatured Current)
SELECT 
    loan_status,
    COUNT(*) AS loan_count,
    CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER() AS DECIMAL(5,2)) AS pct_of_portfolio,
    SUM(loan_amount) AS total_funded_amount,
    SUM(total_payment) AS total_received_amount,
    SUM(total_payment) - SUM(loan_amount) AS net_cash_flow
FROM dbo.raw_financial_loans
GROUP BY loan_status
ORDER BY loan_count DESC;

-- Check 3: Missing values across key underwriting columns
SELECT 
    SUM(CASE WHEN emp_title IS NULL OR LTRIM(RTRIM(emp_title)) = '' THEN 1 ELSE 0 END) AS missing_emp_title,
    SUM(CASE WHEN emp_length IS NULL THEN 1 ELSE 0 END) AS missing_emp_length,
    SUM(CASE WHEN annual_income IS NULL OR annual_income <= 0 THEN 1 ELSE 0 END) AS invalid_income,
    SUM(CASE WHEN dti IS NULL OR dti < 0 THEN 1 ELSE 0 END) AS invalid_dti,
    SUM(CASE WHEN last_payment_date IS NULL THEN 1 ELSE 0 END) AS missing_last_payment_date
FROM dbo.raw_financial_loans;

-- Check 4: Default rate by Credit Grade (A = lowest risk, G = highest risk)
SELECT 
    grade,
    COUNT(*) AS total_loans,
    SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) AS charged_off_count,
    CAST(SUM(CASE WHEN loan_status = 'Charged Off' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(5,2)) AS default_rate_pct,
    CAST(AVG(int_rate) * 100 AS DECIMAL(5,2)) AS avg_interest_rate_pct
FROM dbo.raw_financial_loans
GROUP BY grade
ORDER BY grade ASC;