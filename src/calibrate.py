"""
Phase 3: calibrate probabilities, build the 300-900 score, test it.
Run from the project folder:  python src/calibrate.py
"""
import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split

try:
    from sklearn.frozen import FrozenEstimator
except ImportError:  # older scikit-learn
    FrozenEstimator = None

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_prep import apply_cleaning  # noqa: E402
from src.scoring import band, get_config, score  # noqa: E402

CLEAN_DIR = ROOT / "data" / "clean"
MODELS_DIR = ROOT / "models"
DOCS_DIR = ROOT / "docs"


def make_calibrator(model, method):
    """Wrap the already-trained model so only the probability correction is learned."""
    if FrozenEstimator is not None:
        return CalibratedClassifierCV(FrozenEstimator(model), method=method)
    return CalibratedClassifierCV(model, method=method, cv="prefit")


def main():
    DOCS_DIR.mkdir(exist_ok=True)

    with open(MODELS_DIR / "prep_params.json") as f:
        params = json.load(f)
    features = params["features"]
    target = params["target"]
    seed = params["seed"]

    valid = pd.read_csv(CLEAN_DIR / "valid.csv")
    test = pd.read_csv(CLEAN_DIR / "test.csv")
    X_valid, y_valid = valid[features], valid[target]
    X_test, y_test = test[features], test[target]

    raw_model = joblib.load(MODELS_DIR / "risk_model.joblib")

    # 1. Pick sigmoid or isotonic: fit on half of validation, judge on the other half
    print("=== CHOOSING CALIBRATION METHOD ===")
    calib_part, check_part = train_test_split(
        valid, test_size=0.5, stratify=valid[target], random_state=seed
    )
    results = {}
    for method in ["sigmoid", "isotonic"]:
        cal = make_calibrator(raw_model, method)
        cal.fit(calib_part[features], calib_part[target])
        p = cal.predict_proba(check_part[features])[:, 1]
        results[method] = float(brier_score_loss(check_part[target], p))
        print(f"  {method:9s} Brier score: {results[method]:.5f}  (lower is better)")
    best_method = min(results, key=results.get)
    print("  Chosen:", best_method)

    # 2. Final calibration on the full validation set
    calibrated = make_calibrator(raw_model, best_method)
    calibrated.fit(X_valid, y_valid)

    # 3. Judge on the test set
    raw_test = raw_model.predict_proba(X_test)[:, 1]
    cal_test = calibrated.predict_proba(X_test)[:, 1]
    baseline = np.full(len(y_test), y_valid.mean())

    brier_raw = float(brier_score_loss(y_test, raw_test))
    brier_cal = float(brier_score_loss(y_test, cal_test))
    brier_base = float(brier_score_loss(y_test, baseline))
    auc_raw = float(roc_auc_score(y_test, raw_test))
    auc_cal = float(roc_auc_score(y_test, cal_test))

    print("\n=== CALIBRATION RESULT (test set) ===")
    print(f"Actual default rate         : {y_test.mean() * 100:.2f}%")
    print(f"Average predicted, before   : {raw_test.mean() * 100:.2f}%")
    print(f"Average predicted, after    : {cal_test.mean() * 100:.2f}%")
    print(f"Brier score before          : {brier_raw:.5f}")
    print(f"Brier score after           : {brier_cal:.5f}")
    print(f"Brier if everyone got avg   : {brier_base:.5f}  (calibrated must beat this)")
    print(f"AUC before / after          : {auc_raw:.4f} / {auc_cal:.4f}")

    # Calibration plot
    frac_raw, mean_raw = calibration_curve(y_test, raw_test, n_bins=10, strategy="quantile")
    frac_cal, mean_cal = calibration_curve(y_test, cal_test, n_bins=10, strategy="quantile")
    plt.figure(figsize=(6, 6))
    plt.plot([0, 1], [0, 1], "k--", label="Perfect")
    plt.plot(mean_raw, frac_raw, "o-", label="Before calibration")
    plt.plot(mean_cal, frac_cal, "o-", label="After calibration")
    plt.xlabel("Predicted default probability")
    plt.ylabel("Actual default rate")
    plt.title("Calibration plot (test set)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(DOCS_DIR / "calibration_plot.png", dpi=150)
    plt.close()

    # 4. Score checks
    cfg = get_config()
    grid = np.linspace(0.001, 0.999, 2000)
    assert np.all(np.diff(score(grid)) <= 0), "Score must never rise as risk rises"
    print("\n=== SCORE CHECKS ===")
    print("Check passed: higher risk always gives a lower (or equal) score.")

    scores = score(cal_test)
    pcts = np.percentile(scores, [5, 25, 50, 75, 95])
    print("Score percentiles (5, 25, 50, 75, 95):", [int(x) for x in pcts])
    print(f"Average score of people who did NOT default: {scores[y_test.values == 0].mean():.0f}")
    print(f"Average score of people who DID default    : {scores[y_test.values == 1].mean():.0f}")

    band_names = pd.Series([band(s)["name"] for s in scores])
    print("Share of test borrowers in each band:")
    for b in cfg["bands"]:
        share = (band_names == b["name"]).mean() * 100
        print(f"  {b['name']:10s} (from {b['min']}): {share:5.1f}%")

    plt.figure(figsize=(7, 4))
    plt.hist(scores, bins=40)
    plt.xlabel("Score")
    plt.ylabel("Number of borrowers")
    plt.title("Score distribution (test set)")
    plt.tight_layout()
    plt.savefig(DOCS_DIR / "score_distribution.png", dpi=150)
    plt.close()

    # 5. Three sample borrowers
    samples = {
        "Excellent": dict(utilisation=0.05, age=45, late_30_59=0, debt_ratio=0.15,
                          monthly_income=9000, open_lines=6, late_90=0,
                          real_estate_loans=1, late_60_89=0, dependents=1),
        "Average": dict(utilisation=0.35, age=38, late_30_59=0, debt_ratio=0.35,
                        monthly_income=5400, open_lines=8, late_90=0,
                        real_estate_loans=1, late_60_89=0, dependents=1),
        "Poor": dict(utilisation=0.95, age=29, late_30_59=3, debt_ratio=0.80,
                     monthly_income=2500, open_lines=12, late_90=2,
                     real_estate_loans=0, late_60_89=1, dependents=2),
    }
    sample_df = pd.DataFrame(samples).T
    sample_df["income_missing"] = 0
    sample_df = apply_cleaning(sample_df.astype(float), params)
    sample_prob = calibrated.predict_proba(sample_df[features])[:, 1]

    print("\n=== SAMPLE BORROWERS ===")
    for name, prob in zip(samples, sample_prob):
        s = score(prob)
        print(f"  {name:10s} risk {prob * 100:5.1f}%  score {s}  band: {band(s)['name']}")

    # 6. Save
    joblib.dump(calibrated, MODELS_DIR / "risk_model_calibrated.joblib", compress=3)

    metrics_path = MODELS_DIR / "metrics.json"
    with open(metrics_path) as f:
        metrics = json.load(f)
    metrics["calibration"] = {
        "method": best_method,
        "method_brier_comparison": results,
        "test_brier_before": brier_raw,
        "test_brier_after": brier_cal,
        "test_brier_baseline": brier_base,
        "test_auc_before": auc_raw,
        "test_auc_after": auc_cal,
        "score_percentiles_5_25_50_75_95": [int(x) for x in pcts],
    }
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)

    print("\nSaved: models\\risk_model_calibrated.joblib, config\\score_bands.json")
    print("Saved: docs\\calibration_plot.png, docs\\score_distribution.png")
    print("Phase 3 done.")


if __name__ == "__main__":
    main()