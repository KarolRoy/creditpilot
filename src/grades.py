"""Risk grades A-E from default risk. Cut-offs live in config\\risk_grades.json.

Later Phase 11 steps (pricing, loan limit, decision note) import from here,
so every page gives the same grade for the same risk.
"""
import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
GRADES_FILE = ROOT / "config" / "risk_grades.json"


@lru_cache(maxsize=1)
def load_grades():
    with open(GRADES_FILE) as f:
        data = json.load(f)
    return data["grades"]


def grade_names():
    return [g["grade"] for g in load_grades()]


def grade_for(risk):
    """risk is a fraction, for example 0.094 for 9.4%. Returns 'A' to 'E'."""
    pct = float(risk) * 100
    for g in load_grades():
        if g["max_risk_pct"] is None or pct <= g["max_risk_pct"]:
            return g["grade"]
    return load_grades()[-1]["grade"]


def grade_column(risk_series):
    """Grade for a whole column of risks (fractions). Returns a categorical column."""
    grades = load_grades()
    cuts = [g["max_risk_pct"] / 100 for g in grades if g["max_risk_pct"] is not None]
    bins = [-float("inf")] + cuts + [float("inf")]
    return pd.cut(risk_series, bins=bins, labels=[g["grade"] for g in grades])


if __name__ == "__main__":
    for r in (0.03, 0.094, 0.13, 0.18, 0.40):
        print("risk %.1f%% -> grade %s" % (r * 100, grade_for(r)))