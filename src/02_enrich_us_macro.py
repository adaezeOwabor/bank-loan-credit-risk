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

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# 2021 US Monthly Macroeconomic Indicators (Source: Federal Reserve FRED / BLS)
us_macro_2021 = [
    ("2021-01", 0.09, 1.40, 6.4),
    ("2021-02", 0.08, 1.70, 6.2),
    ("2021-03", 0.07, 2.60, 6.1),
    ("2021-04", 0.07, 4.20, 6.1),
    ("2021-05", 0.06, 5.00, 5.8),
    ("2021-06", 0.08, 5.40, 5.9),
    ("2021-07", 0.10, 5.40, 5.4),
    ("2021-08", 0.09, 5.30, 5.2),
    ("2021-09", 0.08, 5.40, 4.8),
    ("2021-10", 0.08, 6.20, 4.5),
    ("2021-11", 0.08, 6.80, 4.2),
    ("2021-12", 0.08, 7.00, 3.9),
]

df_macro = pd.DataFrame(
    us_macro_2021,
    columns=["issue_year_month", "fed_funds_rate_pct", "us_cpi_yoy_pct", "us_unemployment_pct"]
)

df_macro.to_sql(
    name="us_macro_2021",
    con=engine,
    schema="dbo",
    if_exists="replace",
    index=False
)

print(f"Loaded {len(df_macro)} monthly US macro records into dbo.us_macro_2021!")