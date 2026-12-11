import urllib
import pandas as pd
import pyodbc
from sqlalchemy import create_engine

SERVER_NAME = "MY-DEVICE\\SQLEXPRESS"
DATABASE_NAME = "BankLoanDW"

available_drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
driver = "ODBC Driver 18 for SQL Server" if "ODBC Driver 18 for SQL Server" in available_drivers else "ODBC Driver 17 for SQL Server"

params = urllib.parse.quote_plus(
    f"DRIVER={{{driver}}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
    f"TrustServerCertificate=yes;"
)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)

print("Reading data/financial_loan.csv...")
df = pd.read_csv("data/financial_loan.csv")

# Parse DD-MM-YYYY date columns safely so SQL Server stores true DATE types
date_cols = ["issue_date", "last_credit_pull_date", "last_payment_date", "next_payment_date"]
for col in date_cols:
    df[col] = pd.to_datetime(df[col], format="%d-%m-%Y", errors="coerce")

print(f"Loading {len(df):,} loan records into dbo.raw_financial_loans...")
df.to_sql(
    name="raw_financial_loans",
    con=engine,
    schema="dbo",
    if_exists="replace",
    index=False,
    chunksize=5000
)

print("Done! dbo.raw_financial_loans is loaded into BankLoanDW.")