# CreditPilot - Lender red-flag check (Phase 10)
# Flags mean "Refer for review", never "fraud".
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import IsolationForest

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data" / "clean" / "lc_train.csv"
TEST = ROOT / "data" / "clean" / "lc_test.csv"
OUT = ROOT / "models" / "lc_flags.joblib"

NUM = ["loan_amnt", "annual_inc", "dti", "revol_util",
       "open_acc", "fico", "delinq_2yrs", "emp_years"]
FLAG_RATE = 0.015  # the oddest 1.5% of normal applications get flagged

RULES = {
    "Loan is more than 75% of yearly income":
        lambda d: d["loan_amnt"] / d["annual_inc"].clip(lower=1) > 0.75,
    "Debt-to-income is above 50":
        lambda d: d["dti"] > 50,
    "Card use is above 100%":
        lambda d: d["revol_util"] > 100,
    "Very low income (under 10,000) for a loan this size":
        lambda d: (d["annual_inc"] < 10000) & (d["loan_amnt"] > 5000),
    "Unusually many open accounts (over 40)":
        lambda d: d["open_acc"] > 40,
}


def make_matrix(df):
    x = df[NUM].astype(float).copy()
    x["loan_amnt"] = np.log1p(x["loan_amnt"].clip(lower=0))
    x["annual_inc"] = np.log1p(x["annual_inc"].clip(lower=0))
    x["loan_to_income"] = df["loan_amnt"].astype(float) / df["annual_inc"].astype(float).clip(lower=1)
    return x.fillna(0)


def rule_table(df):
    d = df.copy()
    for c in NUM:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    return pd.DataFrame({name: fn(d) for name, fn in RULES.items()})


def check(df, bundle):
    """Returns a table: odd_score, flagged, reason (same row order as df)."""
    clean = df.copy()
    for c in NUM:
        clean[c] = pd.to_numeric(clean[c], errors="coerce")
    score = -bundle["model"].score_samples(make_matrix(clean))
    odd = score >= bundle["threshold"]
    rules = rule_table(clean)
    reasons = []
    for i in range(len(clean)):
        r = [n for n in rules.columns if rules.iloc[i][n]]
        if odd[i]:
            r.append("Unusual combination compared with normal applications")
        reasons.append("; ".join(r))
    return pd.DataFrame({
        "odd_score": np.round(score, 3),
        "flagged": odd | rules.any(axis=1).values,
        "reason": reasons,
    }, index=df.index)


def train():
    tr = pd.read_csv(TRAIN)
    if len(tr) > 100000:
        tr = tr.sample(100000, random_state=42)
    model = IsolationForest(n_estimators=200, random_state=42, n_jobs=-1)
    model.fit(make_matrix(tr))
    train_scores = -model.score_samples(make_matrix(tr))
    threshold = float(np.quantile(train_scores, 1 - FLAG_RATE))
    bundle = {"model": model, "threshold": threshold, "features": NUM}
    joblib.dump(bundle, OUT)
    return bundle


def evaluate(bundle):
    te = pd.read_csv(TEST)
    res = check(te, bundle)
    odd_only = res["odd_score"] >= bundle["threshold"]
    rules = rule_table(te)
    rule_only = rules.any(axis=1)

    print("\n=== FALSE ALARMS (real, normal applications in the test file) ===")
    print(f"Rows checked: {len(te):,}")
    print(f"Flagged overall:        {res['flagged'].mean()*100:.2f}%")
    print(f"  by Isolation Forest:  {odd_only.mean()*100:.2f}%")
    print(f"  by rules:             {rule_only.mean()*100:.2f}%")
    print("Rule hit rates:")
    for n in rules.columns:
        print(f"  {rules[n].mean()*100:5.2f}%  {n}")

    print("\n=== DO FLAGGED LOANS ACTUALLY DEFAULT MORE? ===")
    print(f"Default rate, flagged:     {te.loc[res['flagged'], 'default'].mean()*100:.1f}%")
    print(f"Default rate, not flagged: {te.loc[~res['flagged'], 'default'].mean()*100:.1f}%")

    print("\n=== DETECTION (artificial odd applications, 500 each) ===")
    base = te.sample(500, random_state=1)
    cases = {}
    a = base.copy(); a["annual_inc"] = 4000; a["loan_amnt"] = 30000
    cases["Tiny income, big loan"] = a
    b = base.copy(); b["dti"] = 90; b["revol_util"] = 140; b["open_acc"] = 45
    cases["Debt stacked to extremes"] = b
    c = base.copy(); c["annual_inc"] = 3000000; c["emp_years"] = 0
    cases["Huge income, no job history"] = c
    d = base.copy(); d["delinq_2yrs"] = 15; d["open_acc"] = 2; d["emp_years"] = 0
    cases["Many past dues, almost no accounts"] = d

    print(f"{'Case':38s}{'Any flag':>10s}{'Forest only':>13s}{'Rules only':>12s}")
    for name, df in cases.items():
        r = check(df, bundle)
        f_only = (r["odd_score"] >= bundle["threshold"]).mean()
        r_only = rule_table(df).any(axis=1).mean()
        print(f"{name:38s}{r['flagged'].mean()*100:9.1f}%{f_only*100:12.1f}%{r_only*100:11.1f}%")


if __name__ == "__main__":
    print("Training red-flag model...")
    bundle = train()
    print("Saved:", OUT)
    evaluate(bundle)