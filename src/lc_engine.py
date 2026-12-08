"""Shared Lending Club scoring engine.

Both Borrower mode and Lender mode use this file, so the same person
always gets the same default risk and the same reasons.
Run from C:\\All\\projects\\creditpilot.
"""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parent.parent
MODEL_FILE = ROOT / "models" / "lc_model.joblib"
CAL_FILE = ROOT / "models" / "lc_model_calibrated.joblib"
PARAMS_FILE = ROOT / "models" / "lc_prep_params.json"
TEST_FILE = ROOT / "data" / "clean" / "lc_test.csv"


@lru_cache(maxsize=1)
def load_assets():
    model = joblib.load(MODEL_FILE)
    cal = joblib.load(CAL_FILE)      # sigmoid (Platt) calibrator since 6B.10
    with open(PARAMS_FILE) as f:
        params = json.load(f)
    return model, cal, params


def calibrate(cal, raw):
    """Raw XGBoost risk -> honest default probability (smooth, no flat parts)."""
    p = min(max(float(raw), 1e-6), 1 - 1e-6)
    x = np.array([[np.log(p / (1 - p))]])
    return float(cal.predict_proba(x)[:, 1][0])


@lru_cache(maxsize=1)
def average_loss_fraction():
    """Average share of the loan lost when a loan defaults (past loans)."""
    df = pd.read_csv(TEST_FILE, usecols=["default", "profit", "loan_amnt"])
    d = df[df["default"] == 1]
    return float((-d["profit"] / d["loan_amnt"]).mean())


def make_row(inp, params):
    """Turn one person (a dict) into the exact columns the model expects.

    - A blank or missing number -> the typical (median) value from training.
    - A blank or missing category -> the most common value from training
      (params["cat_defaults"]); if that is not stored, an 'unknown' value
      that switches every dummy column off.
    """
    clean = dict(inp)
    for col in params["num"]:
        v = clean.get(col)
        if v is None or (isinstance(v, float) and np.isnan(v)):
            clean[col] = params["medians"][col]
    defaults = params.get("cat_defaults", {})
    for col in params["cat"]:
        v = clean.get(col)
        if v is None or (isinstance(v, float) and np.isnan(v)):
            clean[col] = defaults.get(col, "unknown")
    df = pd.DataFrame([clean])
    X = df[params["num"] + params["cat"]]
    X = pd.get_dummies(X, columns=params["cat"])
    X = X.reindex(columns=params["columns"], fill_value=0)
    return X.astype(float)


def score(inp):
    """Return default risk, expected loss and SHAP contributions for one person."""
    model, cal, params = load_assets()
    X = make_row(inp, params)
    raw = float(model.predict_proba(X)[:, 1][0])
    pd_cal = calibrate(cal, raw)
    contrib = model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[0][:-1]
    lgd = average_loss_fraction()
    return {
        "inp": inp,
        "X": X,
        "pd": pd_cal,
        "lgd": lgd,
        "loss": pd_cal * float(inp["loan_amnt"]) * lgd,
        "contrib": [float(c) for c in contrib],
    }


def reasons(result):
    """List of (column, value, contribution), biggest effect first.
    Positive contribution = raises risk. Unused dummy columns are skipped."""
    _, _, params = load_assets()
    prefixes = tuple(c + "_" for c in params["cat"])
    X = result["X"]
    rows = []
    for col, val, c in zip(X.columns, X.iloc[0].tolist(), result["contrib"]):
        is_dummy = col.startswith(prefixes)
        if is_dummy and val == 0:
            continue
        rows.append((col, val, c))
    rows.sort(key=lambda t: abs(t[2]), reverse=True)
    return rows


if __name__ == "__main__":
    # Same values as the default form in Lender > Applicant review.
    demo = {
        "loan_amnt": 12000.0, "annual_inc": 60000.0, "dti": 18.0,
        "revol_util": 50.0, "open_acc": 10.0, "fico": 690.0,
        "delinq_2yrs": 0.0, "emp_years": 5.0,
        "purpose": "debt_consolidation", "home_ownership": "MORTGAGE",
    }
    r = score(demo)
    print("Default risk: %.1f%%" % (r["pd"] * 100))
    print("Expected loss: $%.0f" % r["loss"])
    print("Top reasons:")
    for col, val, c in reasons(r)[:3]:
        print("  %-28s %+.3f" % (col, c))