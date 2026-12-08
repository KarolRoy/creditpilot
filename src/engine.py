"""
Model layer helpers for the app: load saved files, turn user inputs into a
model row, predict default probability. No Streamlit code in this file.
"""
import json
from pathlib import Path

import joblib
import pandas as pd

from src.data_prep import apply_cleaning

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"

# The training data is on a different currency scale. Income is divided by this
# number before it goes to the model. Ratios (debt ratio, utilisation) are not
# affected. This is a placeholder assumption: change it here if needed and note
# it in the decision log.
INR_PER_MODEL_UNIT = 20


def load_context():
    """Load the saved calibrated model and the cleaning settings."""
    with open(MODELS_DIR / "prep_params.json") as f:
        params = json.load(f)
    model = joblib.load(MODELS_DIR / "risk_model_calibrated.joblib")
    return {"model": model, "params": params}


def validate_profile(profile):
    """Return a list of plain-language problems (empty list means OK)."""
    problems = []
    if profile["monthly_income_inr"] <= 0:
        problems.append("Monthly income must be above 0.")
    if profile["monthly_debt_inr"] < 0:
        problems.append("Monthly loan payments cannot be negative.")
    if profile["age"] < 18:
        problems.append("Age must be 18 or more.")
    return problems


def make_model_row(profile, params):
    """Turn the user's form answers into the exact columns the model expects."""
    income = float(profile["monthly_income_inr"])
    row = {
        "utilisation": profile["utilisation_pct"] / 100.0,
        "age": profile["age"],
        "late_30_59": profile["late_30_59"],
        "debt_ratio": profile["monthly_debt_inr"] / income,
        "monthly_income": income / INR_PER_MODEL_UNIT,
        "open_lines": profile["open_lines"],
        "late_90": profile["late_90"],
        "real_estate_loans": profile["real_estate_loans"],
        "late_60_89": profile["late_60_89"],
        "dependents": profile["dependents"],
        "income_missing": 0,
    }
    df = pd.DataFrame([row]).astype(float)
    df = apply_cleaning(df, params)
    return df[params["features"]]


def predict_prob(profile, ctx):
    """Calibrated probability of serious delinquency (0 to 1)."""
    x = make_model_row(profile, ctx["params"])
    return float(ctx["model"].predict_proba(x)[:, 1][0])