"""Default risk -> 300-900 score for the Lending Club model.

Standard scorecard maths (log-odds scaling):
  score = anchor_score + (PDO / ln 2) * ln(odds_good / anchor_odds)
  odds_good = (1 - risk) / risk
PDO = points to double the odds. Higher score = lower default risk.

Run once from C:\\All\\projects\\creditpilot to fit and save the config:
  python src\\lc_score.py
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TEST_FILE = ROOT / "data" / "clean" / "lc_test.csv"
CONFIG_FILE = ROOT / "config" / "score_bands_lc.json"

ANCHOR_SCORE = 600
PDO = 80
SCORE_MIN = 300
SCORE_MAX = 900

# Band names and the lowest score in each band (assumption, shown in the app).
BANDS = [
    {"name": "Excellent", "min": 750},
    {"name": "Very good", "min": 700},
    {"name": "Good", "min": 650},
    {"name": "Fair", "min": 600},
    {"name": "Poor", "min": 550},
    {"name": "Very poor", "min": 300},
]


def load_config():
    with open(CONFIG_FILE) as f:
        return json.load(f)


def risk_to_score(risk, cfg=None):
    """Default risk (0 to 1, number or array) -> score 300 to 900."""
    cfg = cfg or load_config()
    r = np.clip(np.asarray(risk, dtype=float), 1e-4, 0.9999)
    odds_good = (1.0 - r) / r
    s = cfg["anchor_score"] + (cfg["pdo"] / math.log(2)) * np.log(odds_good / cfg["anchor_odds_good"])
    s = np.clip(np.round(s), cfg["score_min"], cfg["score_max"])
    return int(s) if s.ndim == 0 else s.astype(int)


def band_of(score, cfg=None):
    cfg = cfg or load_config()
    for b in sorted(cfg["bands"], key=lambda b: b["min"], reverse=True):
        if score >= b["min"]:
            return b["name"]
    return cfg["bands"][-1]["name"]


def fit_and_save():
    df = pd.read_csv(TEST_FILE, usecols=["pd_cal", "default"])
    avg_risk = float(df["pd_cal"].mean())
    cfg = {
        "note": "US-style estimate built on Lending Club data. Not a CIBIL score.",
        "anchor_score": ANCHOR_SCORE,
        "anchor_odds_good": (1.0 - avg_risk) / avg_risk,
        "anchor_meaning": "A borrower with the average risk of past loans scores 600.",
        "pdo": PDO,
        "score_min": SCORE_MIN,
        "score_max": SCORE_MAX,
        "bands": BANDS,
    }
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)
    return df, cfg, avg_risk


def main():
    df, cfg, avg_risk = fit_and_save()
    df["score"] = risk_to_score(df["pd_cal"].values, cfg)
    df["band"] = df["score"].apply(lambda s: band_of(s, cfg))

    print("Saved:", CONFIG_FILE)
    print("Average predicted risk: %.1f%%  (this scores %d)" % (avg_risk * 100, ANCHOR_SCORE))
    print("Points to double the odds (PDO):", PDO)
    print()
    print("Score spread on the test set:")
    for q in (0, 1, 25, 50, 75, 99, 100):
        print("  %3d%% of borrowers score at or below %d" % (q, np.percentile(df["score"], q)))
    print()
    print("%-10s %8s %7s %14s %14s" % ("Band", "Loans", "Share", "Actual default", "Predicted"))
    for b in cfg["bands"]:
        g = df[df["band"] == b["name"]]
        if len(g) == 0:
            print("%-10s %8d %6s %14s %14s" % (b["name"], 0, "-", "-", "-"))
            continue
        print("%-10s %8d %6.1f%% %13.1f%% %13.1f%%" % (
            b["name"], len(g), 100 * len(g) / len(df),
            100 * g["default"].mean(), 100 * g["pd_cal"].mean()))

    try:
        import lc_engine
        demo = {
            "loan_amnt": 12000.0, "annual_inc": 60000.0, "dti": 18.0,
            "revol_util": 50.0, "open_acc": 10.0, "fico": 690.0,
            "delinq_2yrs": 0.0, "emp_years": 5.0,
            "purpose": "debt_consolidation", "home_ownership": "MORTGAGE",
        }
        r = lc_engine.score(demo)
        s = risk_to_score(r["pd"], cfg)
        print()
        print("Demo applicant: risk %.1f%% -> score %d (%s)" % (r["pd"] * 100, s, band_of(s, cfg)))
    except Exception as e:
        print("Demo skipped:", e)


if __name__ == "__main__":
    main()