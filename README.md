# Bank loan analysis

A small portfolio case study looking at application conversion, loan mix and early repayment risk. The data and results are synthetic, so this is a demonstration project rather than a view of any real lender or borrower.

## What is in here

- `data/` — 2,500 application records in CSV and a SQLite database
- `sql/` — SQLite table definition and analysis queries
- `dashboards/` — portfolio overview and credit risk PNGs
- `scripts/` — Python scripts used to create the sample data and charts

## Reading the numbers

Approval rate is the share of applications that were not rejected. Funded loans are the approved applications that received funding. The observed default rate is defaults divided by funded loans in this sample. Newer loans have had less time to default, so the vintage and risk comparisons should be read with loan age and segment size in mind. The risk grades are sample categories, not a lending policy.

## Use the files

Open `data/bank_loan_applications_2500.csv` in Excel or load it into Power BI. The PNGs are static dashboard views; there is no `.pbix` file in this project. To query the SQLite database, open `data/bank_loan_analysis.sqlite` and run the sections in `sql/bank_loan_analysis.sql` against the `bank_loan_applications` table.

The generator scripts use Python with pandas, NumPy and Matplotlib. Run `scripts/make_dashboard.py` first to create the sample CSV and overview chart, then `scripts/make_risk_dashboard.py` to create the risk page.
