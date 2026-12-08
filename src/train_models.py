"""
Phase 2: train and compare risk models, save the best one.
Run from the project folder:  python src/train_models.py
"""
import json
import time
from pathlib import Path

import joblib
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
MODELS_DIR = ROOT / "models"
DOCS_DIR = ROOT / "docs"


def get_metrics(y_true, prob):
    """Standard scores. Precision/recall/F1 use the 0.5 cut-off."""
    pred = (prob >= 0.5).astype(int)
    return {
        "auc_roc": float(roc_auc_score(y_true, prob)),
        "pr_auc": float(average_precision_score(y_true, prob)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
    }


def main():
    DOCS_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 200)

    with open(MODELS_DIR / "prep_params.json") as f:
        params = json.load(f)
    features = params["features"]
    target = params["target"]
    seed = params["seed"]

    train = pd.read_csv(CLEAN_DIR / "train.csv")
    valid = pd.read_csv(CLEAN_DIR / "valid.csv")
    test = pd.read_csv(CLEAN_DIR / "test.csv")

    X_train, y_train = train[features], train[target]
    X_valid, y_valid = valid[features], valid[target]
    X_test, y_test = test[features], test[target]

    # Defaults are rare (about 1 in 15). This number tells the models
    # to treat each default as that many times more important.
    pos_weight = float((y_train == 0).sum() / (y_train == 1).sum())
    print(f"Class weight for defaulters: {pos_weight:.1f}")

    models = {
        "LogisticRegression": make_pipeline(
            StandardScaler(),
            LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed),
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=200,
            max_depth=12,
            min_samples_leaf=50,
            class_weight="balanced",
            n_jobs=-1,
            random_state=seed,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=4,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=pos_weight,
            eval_metric="logloss",
            tree_method="hist",
            n_jobs=-1,
            random_state=seed,
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=300,
            learning_rate=0.05,
            num_leaves=31,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=pos_weight,
            n_jobs=-1,
            random_state=seed,
            verbose=-1,
        ),
    }

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    rows = []
    fitted = {}

    for name, model in models.items():
        start = time.time()
        print(f"\nTraining {name} ...", flush=True)
        cv_auc = cross_val_score(model, X_train, y_train, cv=skf, scoring="roc_auc")
        model.fit(X_train, y_train)
        prob_valid = model.predict_proba(X_valid)[:, 1]
        m = get_metrics(y_valid, prob_valid)
        m["model"] = name
        m["cv_auc_mean"] = float(cv_auc.mean())
        m["cv_auc_std"] = float(cv_auc.std())
        rows.append(m)
        fitted[name] = model
        print(f"  done in {time.time() - start:.0f}s | valid AUC {m['auc_roc']:.4f}", flush=True)

    table = pd.DataFrame(rows)[
        ["model", "cv_auc_mean", "cv_auc_std", "auc_roc", "pr_auc", "precision", "recall", "f1"]
    ].rename(columns={"auc_roc": "valid_auc_roc"})
    table = table.sort_values("valid_auc_roc", ascending=False).reset_index(drop=True)

    print("\n=== COMPARISON (validation set) ===")
    print(table.round(4).to_string(index=False))
    table.round(4).to_csv(DOCS_DIR / "model_comparison.csv", index=False)

    # Pick the best by validation AUC, then score it ONCE on the test set
    best_name = table.loc[0, "model"]
    best_model = fitted[best_name]
    test_metrics = get_metrics(y_test, best_model.predict_proba(X_test)[:, 1])

    print(f"\nBest model: {best_name}")
    print("=== FINAL TEST SCORES (best model only) ===")
    for k, v in test_metrics.items():
        print(f"  {k:10s}: {v:.4f}")

    model_path = MODELS_DIR / "risk_model.joblib"
    joblib.dump(best_model, model_path, compress=3)
    size_mb = model_path.stat().st_size / (1024 * 1024)

    with open(MODELS_DIR / "metrics.json", "w") as f:
        json.dump(
            {
                "best_model": best_name,
                "features": features,
                "class_weight": pos_weight,
                "comparison_validation": table.round(4).to_dict(orient="records"),
                "test": test_metrics,
            },
            f,
            indent=2,
        )

    print(f"\nSaved model: {model_path} ({size_mb:.1f} MB)")
    print("Saved: models\\metrics.json and docs\\model_comparison.csv")
    print("Phase 2 done.")


if __name__ == "__main__":
    main()