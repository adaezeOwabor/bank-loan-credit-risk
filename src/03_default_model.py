import urllib
import pandas as pd
import pyodbc
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score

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

print("Reading underwriting features from dbo.vw_loan_underwriting...")
df = pd.read_sql("SELECT * FROM dbo.vw_loan_underwriting", engine)
print(f"Loaded {len(df):,} total loans.\n")

# Origination-time features only (strictly no post-origination payment columns)
numeric_features = [
    "annual_income",
    "dti",
    "int_rate",
    "loan_amount",
    "installment",
    "term_months",
    "emp_length_years",
    "has_emp_title",
    "total_acc",
    "payment_to_income_ratio",
    "loan_to_income_ratio",
    "us_cpi_yoy_pct",
    "us_unemployment_pct"
]

categorical_features = [
    "grade",
    "home_ownership",
    "purpose",
    "verification_status"
]

all_features = numeric_features + categorical_features

# Split into matured loans (for training/testing) and active 'Current' loans (for live risk scoring)
matured_df = df[df["is_matured_loan"] == 1].copy()
X = matured_df[all_features]
y = matured_df["is_default"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

# Preprocessing + Balanced Random Forest Pipeline
preprocessor = ColumnTransformer(
    transformers=[
        ("num", SimpleImputer(strategy="median"), numeric_features),
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
    ]
)

clf = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("model", RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    ))
])

print("Training leak-free credit default classifier on 37,478 matured loans...")
clf.fit(X_train, y_train)

# Evaluate on held-out test set
test_probs = clf.predict_proba(X_test)[:, 1]
auc = roc_auc_score(y_test, test_probs)
print(f"\nLeak-Free Origination ROC-AUC Score: {auc:.4f}")

# Extract top feature importances
encoded_cat_names = clf.named_steps["preprocessor"].named_transformers_["cat"].get_feature_names_out(categorical_features)
feature_names = numeric_features + list(encoded_cat_names)
importances = pd.Series(clf.named_steps["model"].feature_importances_, index=feature_names).sort_values(ascending=False)

print("\nTop 10 Underwriting Drivers of Loan Default:")
for feat, score in importances.head(10).items():
    print(f"  - {feat}: {score:.4f}")

# Score ALL 38,576 loans (including active 'Current' loans) and compute Expected Loss
df["default_probability"] = clf.predict_proba(df[all_features])[:, 1].round(4)
df["risk_band"] = pd.cut(
    df["default_probability"],
    bins=[0.0, 0.35, 0.55, 1.0],
    labels=["Low Risk", "Moderate Risk", "High Risk"],
    include_lowest=True
)

# Expected Loss (EL) = Probability of Default (PD) * Exposure at Default (loan_amount) * Portfolio LGD (0.569)
PORTFOLIO_LGD = 0.569
df["expected_loss_usd"] = (df["default_probability"] * df["loan_amount"] * PORTFOLIO_LGD).round(2)

print("\nWriting scored credit risk table to dbo.loan_credit_risk_scored...")
df.to_sql(
    name="loan_credit_risk_scored",
    con=engine,
    schema="dbo",
    if_exists="replace",
    index=False,
    chunksize=5000
)

# Summary of active 'Current' loans flagged as High Risk
active_high_risk = df[(df["loan_status"] == "Current") & (df["risk_band"] == "High Risk")]
print(f"Done! Flagged {len(active_high_risk):,} active 'Current' loans as High Risk (Total Exposure: ${active_high_risk['loan_amount'].sum():,.2f}).")