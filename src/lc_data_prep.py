import pandas as pd
import numpy as np
from pathlib import Path

RAW = Path("data/raw/lendingclub/accepted.csv")
OUT = Path("data/clean/lc_clean.csv")

# Columns we already used.
BASE_COLS = [
    "loan_amnt", "term", "purpose", "annual_inc", "dti", "revol_util",
    "open_acc", "fico_range_low", "fico_range_high", "delinq_2yrs",
    "emp_length", "home_ownership", "issue_d", "loan_status", "int_rate",
    "total_rec_prncp", "total_rec_int", "recoveries", "collection_recovery_fee",
    "installment",
]

# NEW (7 Nov): more facts a lender knows at application time. No payment columns.
NEW_COLS = [
    "inq_last_6mths",      # credit enquiries in the last 6 months
    "pub_rec",             # derogatory public records
    "revol_bal",           # total balance on revolving accounts (USD)
    "total_acc",           # total credit accounts ever opened
    "earliest_cr_line",    # used only to compute credit history length
    "verification_status", # income verified or not
]


def emp_to_num(s):
    if pd.isna(s):
        return np.nan
    s = str(s)
    if s.startswith("<"):
        return 0.0
    if s.startswith("10"):
        return 10.0
    digits = "".join(ch for ch in s if ch.isdigit())
    return float(digits) if digits else np.nan


def main():
    header = list(pd.read_csv(RAW, nrows=0).columns)
    new_present = [c for c in NEW_COLS if c in header]
    new_missing = [c for c in NEW_COLS if c not in header]
    print("New columns found:", new_present)
    if new_missing:
        print("New columns NOT in file (skipped):", new_missing)
    use_cols = BASE_COLS + new_present

    chunks = []
    for chunk in pd.read_csv(RAW, usecols=use_cols, chunksize=200000, low_memory=False):
        chunk = chunk[chunk["loan_status"].isin(["Fully Paid", "Charged Off"])]
        chunk = chunk[chunk["term"].astype(str).str.contains("36")]
        chunk["issue_year"] = pd.to_datetime(
            chunk["issue_d"], format="%b-%Y", errors="coerce"
        ).dt.year
        chunk = chunk[chunk["issue_year"].isin([2013, 2014])]
        chunks.append(chunk)
    df = pd.concat(chunks, ignore_index=True)
    print("Rows after filters:", len(df))

    df["default"] = (df["loan_status"] == "Charged Off").astype(int)
    df["fico"] = (df["fico_range_low"] + df["fico_range_high"]) / 2
    df["emp_years"] = df["emp_length"].map(emp_to_num)
    df["term_months"] = 36

    # Credit history length in years = issue year - year of first credit line.
    if "earliest_cr_line" in df.columns:
        first = pd.to_datetime(df["earliest_cr_line"], format="%b-%Y", errors="coerce").dt.year
        df["credit_hist_years"] = (df["issue_year"] - first).clip(lower=0)

    # Profit per loan. Payment columns are used ONLY here, never as model features.
    df["profit"] = (
        df["total_rec_prncp"] + df["total_rec_int"] + df["recoveries"]
        - df["collection_recovery_fee"] - df["loan_amnt"]
    )

    df = df[(df["annual_inc"] > 0) & (df["loan_amnt"] > 0)]
    df = df[df["dti"].between(0, 100) | df["dti"].isna()]
    df["revol_util"] = df["revol_util"].clip(0, 150)

    keep = [
        "loan_amnt", "term_months", "purpose", "annual_inc", "dti", "revol_util",
        "open_acc", "fico", "delinq_2yrs", "emp_years", "home_ownership",
        "issue_year", "int_rate", "installment", "profit", "default",
    ]
    for c in ["inq_last_6mths", "pub_rec", "revol_bal", "total_acc",
              "credit_hist_years", "verification_status"]:
        if c in df.columns:
            keep.append(c)
    df = df[keep]

    if len(df) > 300000:
        df = df.sample(300000, random_state=42)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)

    print("Saved:", OUT, "| rows:", len(df))
    print("Default rate: %.1f%%" % (df["default"].mean() * 100))
    print("Average profit per loan: %.0f" % df["profit"].mean())
    print("\nDefault rate by purpose:")
    print(df.groupby("purpose")["default"].agg(["mean", "count"]).round(3))
    if "verification_status" in df.columns:
        print("\nDefault rate by income verification:")
        print(df.groupby("verification_status")["default"].agg(["mean", "count"]).round(3))
    print("\nNew feature summary:")
    for c in ["inq_last_6mths", "pub_rec", "revol_bal", "total_acc", "credit_hist_years"]:
        if c in df.columns:
            print("  %-18s median %.1f | max %.0f" % (c, df[c].median(), df[c].max()))
    print("\nMissing values:")
    miss = df.isna().sum()
    print(miss[miss > 0])


if __name__ == "__main__":
    main()