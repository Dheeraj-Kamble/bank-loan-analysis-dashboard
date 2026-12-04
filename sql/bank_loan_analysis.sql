-- Bank Loan Analysis | SQLite 3+
-- Load the CSV into a table named bank_loan_applications before running these queries.
-- application_status values: Rejected, Approved - not funded, Current, Default, Fully paid.

CREATE TABLE IF NOT EXISTS bank_loan_applications (
  application_id INTEGER PRIMARY KEY,
  application_date TEXT NOT NULL,
  loan_id INTEGER,
  applicant_income_usd INTEGER,
  debt_to_income_ratio REAL,
  credit_score INTEGER,
  employment_length TEXT,
  credit_utilization REAL,
  risk_grade TEXT,
  loan_purpose TEXT,
  loan_term_months INTEGER,
  requested_amount_usd INTEGER,
  interest_rate REAL,
  application_status TEXT,
  funded_amount_usd INTEGER,
  recovered_amount_usd REAL,
  outstanding_balance_usd REAL
);

-- 1. Executive portfolio KPIs
SELECT COUNT(*) AS applications,
       SUM(CASE WHEN application_status <> 'Rejected' THEN 1 ELSE 0 END) AS approved_applications,
       ROUND(100.0 * SUM(CASE WHEN application_status <> 'Rejected' THEN 1 ELSE 0 END) / COUNT(*), 1) AS approval_rate_pct,
       SUM(CASE WHEN funded_amount_usd > 0 THEN 1 ELSE 0 END) AS funded_loans,
       SUM(funded_amount_usd) AS total_funded_usd,
       SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) AS defaults,
       ROUND(100.0 * SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) /
         NULLIF(SUM(CASE WHEN funded_amount_usd > 0 THEN 1 ELSE 0 END), 0), 2) AS observed_default_rate_pct,
       ROUND(100.0 * AVG(CASE WHEN funded_amount_usd > 0 THEN interest_rate END), 2) AS avg_funded_interest_pct
FROM bank_loan_applications;

-- 2. Risk grade funnel and observed loss outcomes
SELECT risk_grade,
       COUNT(*) AS applications,
       SUM(CASE WHEN application_status <> 'Rejected' THEN 1 ELSE 0 END) AS approved,
       SUM(CASE WHEN funded_amount_usd > 0 THEN 1 ELSE 0 END) AS funded,
       SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) AS defaults,
       ROUND(100.0 * SUM(CASE WHEN application_status <> 'Rejected' THEN 1 ELSE 0 END) / COUNT(*), 1) AS approval_rate_pct,
       ROUND(100.0 * SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) /
         NULLIF(SUM(CASE WHEN funded_amount_usd > 0 THEN 1 ELSE 0 END), 0), 2) AS default_rate_pct,
       SUM(outstanding_balance_usd) AS outstanding_usd
FROM bank_loan_applications
GROUP BY risk_grade ORDER BY risk_grade;

-- 3. Monthly vintage view. Exposure differs by loan age, so compare cohorts at similar maturity.
SELECT strftime('%Y-%m', application_date) AS vintage_month,
       COUNT(*) AS applications,
       SUM(CASE WHEN funded_amount_usd > 0 THEN 1 ELSE 0 END) AS funded_loans,
       SUM(funded_amount_usd) AS funded_usd,
       SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) AS observed_defaults,
       ROUND(100.0 * SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) /
         NULLIF(SUM(CASE WHEN funded_amount_usd > 0 THEN 1 ELSE 0 END), 0), 2) AS observed_default_rate_pct
FROM bank_loan_applications
GROUP BY vintage_month ORDER BY vintage_month;

-- 4. Risk segmentation by grade and debt-to-income band
WITH segments AS (
 SELECT *, CASE WHEN debt_to_income_ratio < 0.15 THEN '<15%'
                WHEN debt_to_income_ratio < 0.30 THEN '15–29%'
                WHEN debt_to_income_ratio < 0.45 THEN '30–44%'
                ELSE '45%+' END AS dti_band
 FROM bank_loan_applications WHERE funded_amount_usd > 0
)
SELECT risk_grade, dti_band, COUNT(*) AS funded_loans,
       SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) AS defaults,
       ROUND(100.0 * SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) / COUNT(*), 2) AS default_rate_pct,
       ROUND(AVG(interest_rate) * 100, 2) AS avg_interest_pct
FROM segments GROUP BY risk_grade, dti_band ORDER BY risk_grade, dti_band;

-- 5. Loan purpose profitability/risk proxy
SELECT loan_purpose, COUNT(*) AS funded_loans,
       SUM(funded_amount_usd) AS funded_usd,
       ROUND(AVG(interest_rate) * 100, 2) AS avg_interest_pct,
       SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) AS defaults,
       ROUND(100.0 * SUM(CASE WHEN application_status = 'Default' THEN 1 ELSE 0 END) / COUNT(*), 2) AS observed_default_rate_pct,
       SUM(outstanding_balance_usd) AS outstanding_usd
FROM bank_loan_applications WHERE funded_amount_usd > 0
GROUP BY loan_purpose ORDER BY observed_default_rate_pct DESC;

-- 6. High-risk review queue (illustrative policy flags, which should be tuned to lender policy)
SELECT application_id, application_date, risk_grade, credit_score,
       debt_to_income_ratio, credit_utilization, requested_amount_usd,
       interest_rate, application_status
FROM bank_loan_applications
WHERE funded_amount_usd > 0
  AND (risk_grade IN ('E','F') OR debt_to_income_ratio >= 0.40 OR credit_utilization >= 0.80)
ORDER BY risk_grade DESC, debt_to_income_ratio DESC, credit_utilization DESC;


