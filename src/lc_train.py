import json
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.calibration import calibration_curve
from sklearn.metrics import (roc_auc_score, average_precision_score, brier_score_loss,
                             accuracy_score, balanced_accuracy_score, precision_score,
                             recall_score, f1_score, precision_recall_curve)
from xgboost import XGBClassifier

CLEAN = Path("data/clean/lc_clean.csv")
MODELS = Path("models")
DOCS = Path("docs")
DATA = Path("data/clean")

# Only things known at application time. No int_rate, grade, installment or payments.
# 12 Nov: five new numeric features and one new category added (all optional in the app).
NUM = ["loan_amnt", "annual_inc", "dti", "revol_util", "open_acc",
       "fico", "delinq_2yrs", "emp_years",
       "inq_last_6mths", "pub_rec", "revol_bal", "total_acc", "credit_hist_years"]
CAT = ["purpose", "home_ownership", "verification_status"]

# +1 = risk must not fall when the value goes up, -1 = risk must not rise when it goes up,
# 0 = no rule.
MONOTONE = {
    "loan_amnt": 1,
    "annual_inc": -1,
    "dti": 1,
    "revol_util": 1,
    "fico": -1,
    "delinq_2yrs": 1,
    "inq_last_6mths": 1,   # more recent credit enquiries -> never less risky
    "pub_rec": 1,          # more public records -> never less risky
}

APPROVE_LIMIT = 0.15  # same as config\business_rules.json (assumption)


def build_features(df, columns, medians):
    """Turn raw rows into model-ready numbers."""
    X = df[NUM + CAT].copy()
    X = pd.get_dummies(X, columns=CAT)
    X = X.reindex(columns=columns, fill_value=0)
    X = X.fillna(pd.Series(medians))
    return X.astype(float)


def scores(y, p):
    return {
        "auc": round(float(roc_auc_score(y, p)), 4),
        "pr_auc": round(float(average_precision_score(y, p)), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
    }


def to_logit(p):
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p)).reshape(-1, 1)


def class_metrics(y, p, thr):
    pred = (p > thr).astype(int)
    return {
        "accuracy": round(float(accuracy_score(y, pred)), 3),
        "balanced_acc": round(float(balanced_accuracy_score(y, pred)), 3),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 3),
        "recall": round(float(recall_score(y, pred, zero_division=0)), 3),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 3),
    }


def best_f1_threshold(y, p):
    prec, rec, thr = precision_recall_curve(y, p)
    f1s = 2 * prec[:-1] * rec[:-1] / np.maximum(prec[:-1] + rec[:-1], 1e-9)
    return float(thr[int(np.argmax(f1s))])


def main():
    MODELS.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)

    df = pd.read_csv(CLEAN)
    print("Rows:", len(df), "| default rate: %.1f%%" % (df["default"].mean() * 100))

    # 60 / 20 / 20 split (same seed as before, so same rows in each part)
    train, temp = train_test_split(
        df, test_size=0.4, stratify=df["default"], random_state=42)
    valid, test = train_test_split(
        temp, test_size=0.5, stratify=temp["default"], random_state=42)

    # Columns, medians and most-common categories come from TRAIN only (avoids leakage)
    columns = list(pd.get_dummies(train[NUM + CAT], columns=CAT).columns)
    medians = train[NUM].median().to_dict()
    cat_defaults = {c: str(train[c].mode().iloc[0]) for c in CAT}

    Xtr = build_features(train, columns, medians)
    Xva = build_features(valid, columns, medians)
    Xte = build_features(test, columns, medians)
    ytr, yva, yte = train["default"], valid["default"], test["default"]
    print("Features used:", len(columns), "columns")

    mono = "(" + ",".join(str(MONOTONE.get(c, 0)) for c in columns) + ")"
    print("Monotonic constraints:")
    for c in columns:
        if MONOTONE.get(c, 0) != 0:
            print("  %-16s %+d" % (c, MONOTONE[c]))

    models = {
        "LogisticRegression": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=1000)),
        "DecisionTree": DecisionTreeClassifier(
            max_depth=5, min_samples_leaf=500, random_state=42),
        "XGBoost": XGBClassifier(
            n_estimators=600, max_depth=5, learning_rate=0.03,
            subsample=0.8, colsample_bytree=0.8, min_child_weight=20,
            eval_metric="logloss", tree_method="hist", n_jobs=-1,
            random_state=42, monotone_constraints=mono),
    }

    rows = []
    fitted = {}
    probs = {}  # name -> (valid probs, test probs)
    for name, m in models.items():
        m.fit(Xtr, ytr)
        fitted[name] = m
        pv = m.predict_proba(Xva)[:, 1]
        pt = m.predict_proba(Xte)[:, 1]
        probs[name] = (pv, pt)
        sv, st = scores(yva, pv), scores(yte, pt)
        rows.append({
            "model": name,
            "valid_auc": sv["auc"], "test_auc": st["auc"],
            "test_pr_auc": st["pr_auc"], "test_brier": st["brier"],
        })
        print("%-20s valid AUC %.4f | test AUC %.4f | PR-AUC %.4f | Brier %.4f"
              % (name, sv["auc"], st["auc"], st["pr_auc"], st["brier"]))

    comp = pd.DataFrame(rows)
    comp.to_csv(DOCS / "lc_model_comparison.csv", index=False)

    # Calibrate XGBoost with a smooth sigmoid (Platt): fitted on the validation set.
    xgb = fitted["XGBoost"]
    pv_raw = probs["XGBoost"][0]
    cal = LogisticRegression(C=1e6, max_iter=1000)
    cal.fit(to_logit(pv_raw), yva)

    pt_raw = probs["XGBoost"][1]
    pt_cal = cal.predict_proba(to_logit(pt_raw))[:, 1]
    pv_cal = cal.predict_proba(to_logit(pv_raw))[:, 1]
    before, after = scores(yte, pt_raw), scores(yte, pt_cal)
    print("\nXGBoost test Brier before calibration: %.4f | after: %.4f"
          % (before["brier"], after["brier"]))
    print("XGBoost test AUC before: %.4f | after: %.4f"
          % (before["auc"], after["auc"]))
    print("Highest calibrated risk in test set: %.1f%%" % (pt_cal.max() * 100))

    # Accuracy-style table (mentor request). Best-F1 cut-off is picked on VALIDATION.
    probs["XGBoost"] = (pv_cal, pt_cal)
    base_acc = 1 - float(yte.mean())
    table = []
    for name, (pv, pt) in probs.items():
        best_thr = best_f1_threshold(yva, pv)
        cut = np.quantile(pt, 0.90)
        top10 = float(yte[pt >= cut].sum() / yte.sum())
        for label, thr in [("approve limit %.2f" % APPROVE_LIMIT, APPROVE_LIMIT),
                           ("best-F1 cut-off %.3f" % best_thr, best_thr)]:
            r = {"model": name, "cut_off": label,
                 "test_auc": round(float(roc_auc_score(yte, pt)), 4),
                 "top10pct_catches": round(top10, 3)}
            r.update(class_metrics(yte, pt, thr))
            table.append(r)
    acc_table = pd.DataFrame(table)
    acc_table.to_csv(DOCS / "lc_accuracy_table.csv", index=False)
    print("\n=== Accuracy-style metrics (test set) ===")
    print(acc_table.to_string(index=False))
    print("Accuracy of 'nobody defaults': %.3f (so accuracy alone is misleading)" % base_acc)
    print("top10pct_catches = share of all defaulters found in the riskiest 10%% of borrowers")

    # Calibration plot
    plt.figure(figsize=(5, 5))
    for label, p in [("raw", pt_raw), ("calibrated (sigmoid)", pt_cal)]:
        frac, mean_p = calibration_curve(yte, p, n_bins=10, strategy="quantile")
        plt.plot(mean_p, frac, marker="o", label=label)
    plt.plot([0, 0.5], [0, 0.5], "k--", label="perfect")
    plt.xlabel("Predicted default probability")
    plt.ylabel("Actual default rate")
    plt.title("Lending Club: calibration (test set)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(DOCS / "lc_calibration_plot.png", dpi=120)
    plt.close()

    # Save models and settings
    joblib.dump(fitted["XGBoost"], MODELS / "lc_model.joblib", compress=3)
    joblib.dump(cal, MODELS / "lc_model_calibrated.joblib", compress=3)
    joblib.dump(fitted["LogisticRegression"], MODELS / "lc_logreg.joblib", compress=3)
    joblib.dump(fitted["DecisionTree"], MODELS / "lc_tree.joblib", compress=3)
    with open(MODELS / "lc_prep_params.json", "w") as f:
        json.dump({"columns": columns, "medians": medians, "cat_defaults": cat_defaults,
                   "num": NUM, "cat": CAT}, f, indent=2)
    with open(MODELS / "lc_metrics.json", "w") as f:
        json.dump({"comparison": rows, "calibrator": "sigmoid (Platt)",
                   "monotone": MONOTONE,
                   "xgb_test_before": before, "xgb_test_after": after,
                   "accuracy_table": table}, f, indent=2)

    # Save splits; test file carries predictions for the profit curve
    train.to_csv(DATA / "lc_train.csv", index=False)
    valid.to_csv(DATA / "lc_valid.csv", index=False)
    scored = test.copy()
    scored["pd_raw"] = pt_raw
    scored["pd_cal"] = pt_cal
    scored.to_csv(DATA / "lc_test.csv", index=False)

    # Sanity: predicted vs actual default rate by purpose (test set)
    print("\nBy purpose (test set): predicted vs actual default rate")
    out = scored.groupby("purpose").agg(
        predicted=("pd_cal", "mean"), actual=("default", "mean"), n=("default", "size"))
    print(out.round(3).sort_values("actual", ascending=False))

    # Check of the fix: the risky test borrower lowers card use step by step.
    risky = {"loan_amnt": 30000.0, "annual_inc": 25000.0, "dti": 35.0,
             "revol_util": 95.0, "open_acc": 10.0, "fico": 665.0,
             "delinq_2yrs": 3.0, "emp_years": 3.0,
             "inq_last_6mths": 1.0, "pub_rec": 0.0, "revol_bal": 15000.0,
             "total_acc": 20.0, "credit_hist_years": 8.0,
             "purpose": "debt_consolidation", "home_ownership": "RENT",
             "verification_status": cat_defaults["verification_status"]}
    print("\nRisky borrower: card use sweep (risk must not rise as card use falls)")
    for ru in [95, 85, 75, 65, 55, 45, 35]:
        d = dict(risky, revol_util=float(ru))
        Xr = build_features(pd.DataFrame([d]), columns, medians)
        raw = float(xgb.predict_proba(Xr)[:, 1][0])
        pc = float(cal.predict_proba(to_logit([raw]))[:, 1][0])
        print("  card use %3d%%  raw %.4f  calibrated %.1f%%" % (ru, raw, pc * 100))

    print("\nSaved models, metrics, plots and splits.")


if __name__ == "__main__":
    main()