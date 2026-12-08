"""
Phase 1: load, explore, clean, add features, split.
Run from the project folder:  python src\data_prep.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
RAW_CANDIDATES = [
    ROOT / "data" / "raw" / "cs-training.csv",
    ROOT / "data" / "raw" / "GiveMeSomeCredit" / "cs-training.csv",
]
CLEAN_DIR = ROOT / "data" / "clean"
MODELS_DIR = ROOT / "models"
SEED = 42

TARGET = "default"

RENAME = {
    "SeriousDlqin2yrs": TARGET,
    "RevolvingUtilizationOfUnsecuredLines": "utilisation",
    "age": "age",
    "NumberOfTime30-59DaysPastDueNotWorse": "late_30_59",
    "DebtRatio": "debt_ratio",
    "MonthlyIncome": "monthly_income",
    "NumberOfOpenCreditLinesAndLoans": "open_lines",
    "NumberOfTimes90DaysLate": "late_90",
    "NumberRealEstateLoansOrLines": "real_estate_loans",
    "NumberOfTime60-89DaysPastDueNotWorse": "late_60_89",
    "NumberOfDependents": "dependents",
}

LATE_COLS = ["late_30_59", "late_60_89", "late_90"]

# Upper limits for extreme values (edit here if needed)
CAPS = {
    "utilisation": 2.0,
    "debt_ratio": 5.0,
    "monthly_income": 100000,
    "late_30_59": 10,
    "late_60_89": 10,
    "late_90": 10,
    "open_lines": 40,
    "real_estate_loans": 10,
    "dependents": 10,
}

# Columns that may have missing values, filled with the TRAIN median
FILL_COLS = ["monthly_income", "dependents"] + LATE_COLS

FEATURES = [
    "utilisation", "age", "late_30_59", "debt_ratio", "monthly_income",
    "open_lines", "late_90", "real_estate_loans", "late_60_89", "dependents",
    "income_missing", "total_late", "income_per_person",
]


def add_features(df):
    """Create extra columns from the cleaned ones. Reused later by the app."""
    df = df.copy()
    df["total_late"] = df["late_30_59"] + df["late_60_89"] + df["late_90"]
    df["income_per_person"] = df["monthly_income"] / (df["dependents"] + 1)
    return df


def apply_cleaning(df, params):
    """Fill missing values, cap extremes, add features. Reused later by the app."""
    df = df.copy()
    for col, value in params["medians"].items():
        df[col] = df[col].fillna(value)
    for col, cap in params["caps"].items():
        df[col] = df[col].clip(lower=0, upper=cap)
    return add_features(df)


def find_raw_file():
    for path in RAW_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError(
        "cs-training.csv not found. Put it in data\\raw\\ (or data\\raw\\GiveMeSomeCredit\\)."
    )


def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load
    raw_path = find_raw_file()
    print("Reading:", raw_path)
    df = pd.read_csv(raw_path)
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
    missing_cols = [c for c in RENAME if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Expected columns not found: {missing_cols}")
    df = df.rename(columns=RENAME)[list(RENAME.values())]

    # 2. Explore
    print("\n=== EXPLORE ===")
    print("Rows, columns:", df.shape)
    print("Default rate: %.2f%%" % (df[TARGET].mean() * 100))
    print("Missing values per column:")
    print(df.isna().sum()[lambda s: s > 0].to_string())
    for col in LATE_COLS:
        print(f"Rows with error codes 96/98 in {col}:", int(df[col].isin([96, 98]).sum()))
    print("Rows with age under 18:", int((df["age"] < 18).sum()))

    # 3. Basic cleaning (rules that do not depend on the data split)
    df["income_missing"] = df["monthly_income"].isna().astype(int)
    for col in LATE_COLS:
        df.loc[df[col].isin([96, 98]), col] = np.nan
    df = df[df["age"] >= 18].reset_index(drop=True)

    # 4. Split first (70% train, 15% validation, 15% test), same class balance in each
    train, temp = train_test_split(
        df, test_size=0.30, stratify=df[TARGET], random_state=SEED
    )
    valid, test = train_test_split(
        temp, test_size=0.50, stratify=temp[TARGET], random_state=SEED
    )

    # 5. Fill values come from TRAIN only, so the test set stays truly unseen
    params = {
        "medians": {c: float(train[c].median()) for c in FILL_COLS},
        "caps": CAPS,
        "features": FEATURES,
        "target": TARGET,
        "seed": SEED,
    }
    train = apply_cleaning(train, params)
    valid = apply_cleaning(valid, params)
    test = apply_cleaning(test, params)

    # 6. Checks
    for name, part in [("train", train), ("valid", valid), ("test", test)]:
        assert part[FEATURES].isna().sum().sum() == 0, f"{name} still has missing values"

    # 7. Save
    train.to_csv(CLEAN_DIR / "train.csv", index=False)
    valid.to_csv(CLEAN_DIR / "valid.csv", index=False)
    test.to_csv(CLEAN_DIR / "test.csv", index=False)
    with open(MODELS_DIR / "prep_params.json", "w") as f:
        json.dump(params, f, indent=2)

    print("\n=== RESULT ===")
    for name, part in [("train", train), ("valid", valid), ("test", test)]:
        print(f"{name:5s}: {len(part):6d} rows, default rate {part[TARGET].mean() * 100:.2f}%")
    print("Medians used for filling:", params["medians"])
    print("Saved to:", CLEAN_DIR)
    print("Saved settings to:", MODELS_DIR / "prep_params.json")
    print("No missing values left. Phase 1 done.")


if __name__ == "__main__":
    main()