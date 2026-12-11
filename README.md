<div align="center">

# 🏦 Bank Loan Portfolio & Credit Risk Underwriting Analytics

### From raw loan records to an early-warning risk watchlist: SQL Server · Python · Power BI

![SQL Server](https://img.shields.io/badge/MS%20SQL%20Server-T--SQL-CC2927?logo=microsoftsqlserver&logoColor=white)
![Python](https://img.shields.io/badge/Python-pandas%20%7C%20scikit--learn-3776AB?logo=python&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-3--page%20dashboard-F2C811?logo=powerbi&logoColor=black)
![ROC-AUC](https://img.shields.io/badge/ROC--AUC-0.6947-6B46C1)

[📊 Dashboard](https://app.powerbi.com/view?r=eyJrIjoiZmE1MTFiZWQtYmE1MC00MjA4LWE3NWItMGU4YmM3NzcyMjBlIiwidCI6ImVjMWMwMmY5LTg1NDQtNDE0NS05Yjk5LWViM2NmNDNjM2M1YiJ9) · [🔍 SQL Audit](sql/01_data_quality_audit.sql) · [🧱 Underwriting View](sql/02_underwriting_views.sql) · [🐍 Risk Model](src/03_default_model.py) · [📁 Power BI File](dashboard/bank_loan_credit_risk.pbix)

![Dashboard summary](dashboard/summary.png)

</div>

---

## 📌 TL;DR

| | |
|---|---|
| **Portfolio** | 38,576 consumer loans · **$435.76M** funded · 2021 origination cohorts · 50 US states |
| **The problem** | Credit grades alone don't stop losses: **13.82%** of loans charged off, losing **$28.25M** in net cash flow, equal to **43%** of the net cash flow earned on good loans |
| **What I built** | Audited the data in T-SQL → enriched it with 2021 Fed/BLS macro data → engineered underwriting ratios in a SQL view → trained a leak-free Random Forest → scored every loan → Power BI dashboard on top |
| **Model** | Balanced Random Forest on 37,478 matured loans, **0.6947 ROC-AUC** using origination-time data only. On held-out loans, actual default rises from **5.6% → 12.3% → 26.0%** across Low / Moderate / High risk bands |
| **Key finding** | 60-month loans in Grades D–G default at **30.2%** and account for **$9.7M (34%)** of all net charge-off losses |
| **Action list** | **856 active "Current" loans** flagged High Risk, **$14.84M** in live principal, ready for proactive servicing outreach |

---

## 📑 Table of Contents

1. [Background & Business Questions](#1-background--business-questions)
2. [Key Findings](#2-key-findings)
3. [Recommendations](#3-recommendations)
4. [Risk Model](#4-risk-model)
5. [Architecture, Data Model & Engineering Safeguards](#5-architecture-data-model--engineering-safeguards)
6. [Power BI Dashboard](#6-power-bi-dashboard)
7. [Repository Structure](#7-repository-structure)
8. [How to Reproduce](#8-how-to-reproduce)
9. [Caveats & Limitations](#9-caveats--limitations)
10. [Next Steps](#10-next-steps)

---

## 1. Background & Business Questions

Lenders earn interest from performing borrowers, but every charge-off erases principal. If underwriting relies on broad credit grades alone, losses on high-risk cohorts quietly eat the income earned elsewhere in the book.

Written from the viewpoint of an internal **Credit Risk & Portfolio Analytics** team, this project answers four questions for Credit Policy, Finance and Collections leadership:

| Area | Question |
|---|---|
| 💵 **Portfolio profitability** | How do collections compare with funded principal across performing and charged-off loans? |
| 🏷️ **Risk pricing & term structure** | Do interest rates across Grades A–G and 36- vs 60-month terms pay for the defaults they carry? |
| 📉 **Affordability & macro context** | How do DTI, loan-to-income (LTI) and payment-to-income (PTI) relate to default, alongside 2021 inflation and unemployment? |
| 🚨 **Early warning** | Which active, still-unmatured loans look risky *today*, so servicing can reach out before the first missed payment? |

---

## 2. Key Findings

### 2.1 Portfolio cash flow: good loans carry the book, bad loans give a lot back

| Loan status | Loans | Share | Funded | Collected | Net cash flow* | Avg rate | Avg DTI |
|---|---:|---:|---:|---:|---:|---:|---:|
| ✅ Fully Paid | 32,145 | 83.33% | $351.36M | $411.59M | **+$60.23M** | 11.64% | 13.17% |
| ❌ Charged Off | 5,333 | 13.82% | $65.53M | $37.28M | **−$28.25M** | 13.88% | 14.00% |
| ⏳ Current (unmatured) | 1,098 | 2.85% | $18.87M | $24.20M | +$5.33M | 15.10% | 14.72% |
| **Total** | **38,576** | 100% | **$435.76M** | **$473.07M** | **+$37.31M** | 12.05% | 13.33% |

<sub>*Net cash flow = collected − funded. It is not accounting profit: it ignores funding costs, servicing costs and fees. Current loans are still being repaid, so their figure will change.</sub>

- **Good Loans** (Fully Paid + Current): 33,243 loans (**86.18%**), $370.22M funded, $435.79M collected → **+$65.56M**.
- **Bad Loans** (Charged Off): 5,333 loans (**13.82%**). Only **56.9%** of funded principal was recovered before charge-off, so about **43.1%** of the principal was lost.
- Charge-offs erase **43.1%** of the net cash flow earned on good loans.
- Charged-off loans carried a *higher* average rate than fully paid ones (13.88% vs 11.64%), which was not enough to cover the losses.

### 2.2 Credit grades sort risk correctly, but upper-grade pricing leaves little cushion

| Grade | Loans | Charge-offs | Default rate* | Avg interest rate |
|:--:|---:|---:|---:|---:|
| A | 9,689 | 552 | **5.70%** | 7.35% |
| B | 11,674 | 1,343 | **11.50%** | 11.03% |
| C | 7,904 | 1,266 | **16.02%** | 13.55% |
| D | 5,182 | 1,072 | **20.69%** | 15.71% |
| E | 2,786 | 691 | **24.80%** | 17.71% |
| F | 1,028 | 311 | **30.25%** | 19.74% |
| G | 313 | 98 | **31.31%** | 21.40% |

<sub>*Charged-off ÷ all loans in the grade (Current loans are in the denominator, so true default rates are slightly higher).</sub>

Default rates rise steadily from A to G, so the grading works directionally. From Grade E onward, roughly one in four to one in three loans is written off, and the extra interest does not offset the lost principal.

### 2.3 What drives default beyond grade

Default rates below use **matured loans only** (Fully Paid + Charged Off), so unfinished loans don't distort them.

| Segment | Default rate | Takeaway |
|---|---:|---|
| 36-month term | **10.7%** | |
| 60-month term | **25.0%** | Longer terms carry **2.3×** the default rate |
| Grades D–G on 60 months | **30.2%** | 4,555 loans, $75.4M funded, **$9.7M (34%)** of net charge-off losses |
| Small business purpose | **26.7%** | vs. 15.0% for debt consolidation |
| Loan-to-income ≤ 0.10 | 10.9% | |
| Loan-to-income > 0.30 | **22.3%** | Default roughly doubles as loans get large relative to income |

> 💡 **Counter-intuitive result:** loans with *Verified* income default **more** (16.5%) than *Not Verified* (12.4%). Lenders typically send riskier applicants to verification, so verification flags risk rather than reducing it. It is not a reliable policy lever on its own.

### 2.4 Origination growth in 2021

Monthly applications grew **1.85×**, from **2,332 in January to 4,314 in December**, while US CPI inflation rose from 1.4% to 7.0%. The two moved together, but this dataset can't show that inflation caused the growth. The book is tilted toward debt consolidation (about 18K of 38.6K loans) and **73.2%** 36-month terms (26.8% are 60-month).

---

## 3. Recommendations

| # | Recommendation | Owner | Evidence | Impact sizing |
|:--:|---|---|---|---|
| **1** | **Limit 60-month terms to Grades A–C.** Cap Grades D–G at 36 months. | Credit Policy | 60-month loans default at 25.0% vs 10.7%. `term_months` is the #2 model driver. | 60-month D–G loans caused **$9.7M** of the $28.2M net charge-off loss |
| **2** | **Add loan-to-income and payment-to-income ceilings**, starting with an LTI cap near 0.30 and a PTI ceiling (≈12% as a starting point to be calibrated) for Grades D–E. | Underwriting | Default doubles above LTI 0.30; LTI and PTI both outrank raw DTI in the model | 5,882 matured loans sit above LTI 0.30 at a 22.3% default rate |
| **3** | **Tighten small-business lending**: lower LTI ceilings and require cash-flow documentation. | Product & Portfolio Strategy | 26.7% default; `purpose_small business` is a top-10 model driver | $3.3M net charge-off loss on 1,703 matured small-business loans |
| **4** | **Run proactive outreach on the 856 High-Risk active loans**: payment reminders and hardship workflows *before* the first missed payment. | Collections & Servicing | Scored 1,098 Current loans; 856 in the High Risk band (`default_probability > 0.55`) | **$14,841,425** live principal. Use the Details page watchlist |

> The best way to prove Recommendation 4 is to measure it. Run outreach on half of the High-Risk list, hold the rest back as a control group, and compare missed-payment rates.

---

## 4. Risk Model

**Goal:** rank loans by default risk using only information the bank has at the moment of approval.

| Design choice | Why |
|---|---|
| **Train on matured loans only** (37,478: 32,145 Fully Paid + 5,333 Charged Off) | The 1,098 Current loans have no final outcome. Treating them as "not defaulted" would bias the model (right-censoring) |
| **Origination-time features only** | `total_payment`, `last_payment_date`, `last_credit_pull_date` and `next_payment_date` are excluded because they describe what happened *after* approval (target leakage) |
| **Balanced Random Forest** (`class_weight="balanced"`, 200 trees, depth 8) | Only ~14% of loans default; balancing stops the model ignoring them |
| **sklearn Pipeline** (median imputation + one-hot encoding) | The same preprocessing is applied to training, test and live scoring |
| **Score all 38,576 loans** | Current loans are the live use case; each gets a PD, a risk band and an expected loss |

**Performance:** ROC-AUC **0.6947** on a 25% stratified hold-out. For application-time credit data, where much of default risk comes from later life events, this is a realistic range. The model's value is **ranking**, shown below.

### Do the risk bands separate good from bad? (held-out loans)

| Risk band | Rule | Loans | Actual default rate |
|---|---|---:|---:|
| 🟢 Low | PD ≤ 0.35 | 2,397 | **5.6%** |
| 🟡 Moderate | 0.35 < PD ≤ 0.55 | 4,488 | **12.3%** |
| 🔴 High | PD > 0.55 | 2,485 | **26.0%** |

Real default rates climb from Low to High, and the High band defaults about **4.6×** as often as the Low band.

### Top 10 origination drivers of default

| Rank | Feature | What it is | Importance |
|:--:|---|---|---:|
| 1 | `int_rate` | Interest rate at origination | 0.2078 |
| 2 | `term_months` | 36 vs 60-month term | 0.1429 |
| 3 | `grade_A` | Prime grade indicator | 0.1052 |
| 4 | `loan_to_income_ratio` | Funded principal ÷ annual income | 0.0735 |
| 5 | `annual_income` | Stated annual income | 0.0618 |
| 6 | `payment_to_income_ratio` | Annualised installment ÷ income | 0.0539 |
| 7 | `installment` | Monthly payment | 0.0395 |
| 8 | `dti` | Debt-to-income ratio | 0.0356 |
| 9 | `loan_amount` | Funded principal | 0.0307 |
| 10 | `purpose_small business` | Small-business purpose | 0.0271 |

The engineered ratios (LTI 0.0735, PTI 0.0539) both outrank raw `dti` (0.0356), which is why the SQL view builds them. Feature importance shows what the model *used*; it does not prove causation. `int_rate` and `grade` come from the lender's own pricing model, so they already summarise risk assessed at origination.

---

## 5. Architecture, Data Model & Engineering Safeguards

### Pipeline

```mermaid
flowchart TD
    A[financial_loan.csv] --> B[Python: parse DD-MM-YYYY dates<br/>01_load_loan_data.py]
    B --> C[(SQL Server<br/>BankLoanDW)]
    D[2021 Fed / BLS macro data] --> E[Python loader<br/>02_enrich_us_macro.py]
    E --> C
    C --> F[T-SQL view<br/>vw_loan_underwriting]
    F --> G[Random Forest default model<br/>03_default_model.py]
    G --> H[(loan_credit_risk_scored)]
    H --> I[Power BI 3-page dashboard]
```

### Data model

```mermaid
erDiagram
    raw_financial_loans }o--|| us_macro_2021 : "joined on issue month"
    raw_financial_loans ||--|| vw_loan_underwriting : "engineered view"
    vw_loan_underwriting ||--|| loan_credit_risk_scored : "scored by model"
    raw_financial_loans {
        int id PK
        int member_id
        date issue_date
        string grade
        string term
        float int_rate
        int loan_amount
        string loan_status
    }
    us_macro_2021 {
        string issue_year_month PK
        float fed_funds_rate_pct
        float us_cpi_yoy_pct
        float us_unemployment_pct
    }
    loan_credit_risk_scored {
        int loan_id PK
        float default_probability
        string risk_band
        float expected_loss_usd
    }
```

**Grain:** one row per loan (38,576 unique `id`s and `member_id`s). **Dimensions:** origination month, state, purpose, home ownership, grade (A–G), term (36/60). **Measures:** funded principal, collected payments, net cash flow, PTI, LTI, PD, expected loss.

### Engineering safeguards

| Safeguard | What was done | Why it matters |
|---|---|---|
| **Date normalisation** (`01_load_loan_data.py`) | Parsed 4 `DD-MM-YYYY` columns in pandas with an explicit format before loading | SQL Server's default US parser fails on dates like `13-09-2021` and can silently swap day and month on `05-06-2021` |
| **Key & validity audit** (`01_data_quality_audit.sql`) | Confirmed 38,576 unique loan IDs and borrower IDs; **0** invalid incomes and **0** invalid DTIs | Duplicates would inflate every total |
| **Missing job titles** | 1,438 blank `emp_title`s (3.73%) set to `'Not Provided'` with a `has_emp_title` flag | Keeps these borrowers and keeps missingness as a signal |
| **Matured vs unmatured split** | `is_matured_loan` flag separates 37,478 matured loans from 1,098 Current | Removes right-censoring bias from training |
| **Zero-leakage features** (`03_default_model.py`) | Post-origination columns excluded | Predictions reflect what is knowable at application time |
| **Ratio engineering** (`02_underwriting_views.sql`) | `payment_to_income_ratio`, `loan_to_income_ratio`, `dti_risk_tier`, numeric `term_months` and `emp_length_years`, with `NULLIF` guards against divide-by-zero | Reusable features; Python and Power BI share one definition |
| **Macro enrichment** | Joined monthly Fed Funds rate, CPI YoY and unemployment by issue month | Adds economic context to each origination cohort |
| **Non-destructive cleaning** | All logic lives in a view over `raw_financial_loans` | Raw data stays untouched and traceable |

---

## 6. Power BI Dashboard

Connected to `BankLoanDW.dbo.loan_credit_risk_scored` (SQL Server **Import** mode), with slicers synced across all pages: **Good vs Bad Loan · Grade · State · Risk Band**.

### Page 1: Summary
Executive KPIs (38.6K applications · $435.8M funded · $473.1M received · 12.0% avg interest · 13.3% avg DTI), Good vs Bad loan donuts (86.2% / 13.8%), and a loan-status matrix with month-to-date metrics.

![Summary page](dashboard/summary.png)

### Page 2: Overview
Monthly origination trend (Jan–Dec 2021), applications by employment length, term split (73.2% / 26.8%), loan purpose and home ownership.

![Overview page](dashboard/overview.png)

### Page 3: Details & Risk Watchlist
Loan-level table with ID, purpose, grade, funded amount, interest rate, amount collected, risk band, default probability and expected loss. Filter **Risk Band = High Risk** and **Good vs Bad = Good** to produce the outreach list for Recommendation 4.

![Details page](dashboard/details.png)

---

## 7. Repository Structure

```text
bank-loan-credit-risk/
├── dashboard/
│   ├── bank_loan_credit_risk.pbix      # Power BI 3-page underwriting & risk report
│   ├── summary.png                     # Summary page screenshot
│   ├── overview.png                    # Overview page screenshot
│   └── details.png                     # Details & Risk Watchlist screenshot
├── data/                               # Raw CSV lives here (gitignored)
├── sql/
│   ├── 01_data_quality_audit.sql       # Row/ID checks, status mix, missing values, default by grade
│   └── 02_underwriting_views.sql       # Feature-engineering view: PTI, LTI, DTI tiers, macro join
├── src/
│   ├── 01_load_loan_data.py            # CSV ingestion & date normalisation
│   ├── 02_enrich_us_macro.py           # 2021 Fed Funds, CPI & unemployment loader
│   └── 03_default_model.py             # Leak-free Random Forest, scoring & expected loss
├── requirements.txt                    # Python dependencies
├── .gitignore                          # Excludes raw CSVs, caches, virtual environments
└── README.md
```

---

## 8. How to Reproduce

**Prerequisites:** SQL Server (the project used SQL Server Express) with SSMS, [Microsoft ODBC Driver 17 or 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server), Python 3.10+, and Power BI Desktop. Update `SERVER_NAME` in the three Python scripts to match your instance (the project used `MY-DEVICE\SQLEXPRESS`).

```text
# requirements.txt
pandas
scikit-learn
sqlalchemy
pyodbc
```

**1. Create the database** (in SSMS)
```sql
CREATE DATABASE BankLoanDW;
```

**2. Load the data.** Save `financial_loan.csv` in `data/`, then:
```bash
pip install -r requirements.txt
py src/01_load_loan_data.py
py src/02_enrich_us_macro.py
```

**3. Build the audit & view.** Run `sql/01_data_quality_audit.sql` and `sql/02_underwriting_views.sql` in SSMS.

**4. Train and score.**
```bash
py src/03_default_model.py
```

**5. Open the report.** Open `dashboard/bank_loan_credit_risk.pbix` in Power BI Desktop. Data is embedded; click **Refresh** to pull live from `BankLoanDW`.

> 🔁 Pipeline order matters: loaders → SQL view → model → dashboard. The model reads the view, and Power BI reads the scored table.

---

## 9. Caveats & Limitations

- **Probabilities are risk scores, not calibrated PDs.** Balanced class weights push predictions upward: the average predicted PD on held-out loans is ≈0.45 against an actual default rate of ≈0.14. The risk *bands* rank well (see §4), but `default_probability` should not be read literally as "45% chance".
- **Expected loss is a rough, conservative estimate.** EL = PD × exposure × a single flat factor (0.569) and uses the original loan amount. Observed principal recovery on charged-off loans is 56.9%, which implies an observed loss given default of about **43.1%**. Before using dollar EL for reserves, the factor should be re-derived, PDs calibrated, and exposure replaced with outstanding balance (see Next Steps).
- **Scored table includes training loans.** Matured loans were partly used to train the model, so their scores look better than they would on new data. Quote the held-out figures (AUC 0.6947, lift table) as the honest performance; Current loans are the only ones the model has never seen.
- **One year of macro data.** With 12 monthly values, CPI and unemployment move almost in mirror image and behave like a "month of issue" label. Treat macro effects as correlational; a multi-year history would be needed to test economic sensitivity.
- **"Good Loan" includes Current loans.** This is a dashboard convention, not a verified outcome. Current loans' cash flow is still evolving.
- **Right-censoring.** Current loans (2.85%) are excluded from training; very recent cohorts may default later than the data shows.
- **Descriptive, not causal.** Findings such as "60-month loans default more" show association; term is partly chosen by the lender's grade and the borrower's circumstances.
- **Fair-lending review.** The model uses no protected attributes (e.g. age, race, gender), but any production credit model would still need fair-lending and explainability review.

---

## 10. Next Steps

- [ ] **Re-derive LGD** from recovery data (by grade / term), then refresh `expected_loss_usd`.
- [ ] **Calibrate probabilities** (train without class weights or use `CalibratedClassifierCV`) so PD can be used in dollars.
- [ ] **Time-based validation**: train on earlier months, test on later ones.
- [ ] **Multi-year macro history** to test genuine economic sensitivity.
- [ ] **Outstanding-balance exposure (EAD)** for active loans, instead of original principal.
- [ ] **A/B-test the outreach program** on the High-Risk watchlist and measure lift in on-time payments.
- [ ] Add **DAX measure documentation** and a short GIF walkthrough of the dashboard.

---

<div align="center">

**Built by Adaeze Celine Owabor** · [GitHub](https://github.com/adaezeOwabor) · [LinkedIn](https://linkedin.com/in/your-profile)

*Open to Data Analyst · Analytics Engineer · Credit Risk Analytics roles.*

</div>
