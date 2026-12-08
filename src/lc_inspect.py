import pandas as pd
from pathlib import Path

RAW = Path("data/raw/lendingclub/accepted.csv")

WANT = [
    "loan_amnt", "term", "purpose", "annual_inc", "dti", "revol_util",
    "open_acc", "fico_range_low", "fico_range_high", "delinq_2yrs",
    "emp_length", "home_ownership", "issue_d", "loan_status", "int_rate",
    "total_rec_prncp", "total_rec_int", "recoveries",
    "collection_recovery_fee", "installment",
]

head = pd.read_csv(RAW, nrows=5)
cols = list(head.columns)
print("Total columns:", len(cols))
print("Wanted but MISSING:", [c for c in WANT if c not in cols])
print("\nFirst 5 rows of the columns we need:")
print(head[[c for c in WANT if c in cols]].to_string())

small = pd.read_csv(RAW, usecols=["loan_status", "term", "issue_d"], low_memory=False)
print("\nTotal rows:", len(small))
print("\nloan_status counts:")
print(small["loan_status"].value_counts(dropna=False))

done = small[small["loan_status"].isin(["Fully Paid", "Charged Off"])].copy()
done["year"] = pd.to_datetime(done["issue_d"], format="%b-%Y", errors="coerce").dt.year
print("\nFinished loans by term:")
print(done["term"].value_counts())
print("\nFinished 36-month loans by issue year:")
print(done[done["term"].astype(str).str.contains("36")]["year"].value_counts().sort_index())