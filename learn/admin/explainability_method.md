---
title: Explainability Method (TreeSHAP and Red Flags)
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Explainability Method (TreeSHAP and Red Flags)

## How are "Why this score" and "Why the model predicted this" computed?
Both Borrower **Why this score** (`src/modules/borrower_why.py`) and Lender **Applicant review** (`src/modules/lender_review.py`) compute exact **TreeSHAP** feature contributions directly via XGBoost's booster (`model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[0][:-1]`). The final element `[:-1]` drops the constant baseline bias term so only per-feature log-odds contributions remain. Positive values (`c > 0`) increase predicted default risk; negative values (`c < 0`) decrease predicted default risk.

## How are one-hot categorical columns and tiny contributions handled in the UI?
In `lc_engine.reasons()` and `lender_review.py`, one-hot categorical dummy columns whose value is `0` (`val == 0`) are skipped so only the active category (for example, `purpose_debt_consolidation` or `home_ownership_MORTGAGE`) appears. In Borrower **Why this score**, `build_items()` additionally filters out contributions with `abs(c) < 0.005` and skips the 6 extra optional features not collected on the Borrower form, mapping contribution magnitudes into `a little` (`< 0.04`), `somewhat` (`0.04-0.10`), and `a lot` (`>= 0.10`).

## How does the Borrower Improve simulator guarantee honest explanations?
`src/modules/borrower_improve.py` contains zero hardcoded point formulas. Every slider move, step-by-step table entry, and **Goal mode** candidate runs `lc_engine.score()` and `lc_score.risk_to_score()` live on the modified profile. Only three actionable levers (`revol_util`, `dti`, `loan_amnt`) from `config/features_lc.json` are permitted, while `never_advise` blocks `fico`, `age`, and `dependents`. Monotonic XGBoost constraints prevent counterfactual inversions.

## How does the Red flags anomaly detector work technically?
`src/lc_flags.py` combines **5 deterministic rules** (`loan_amnt/annual_inc > 0.75`, `dti > 50`, `revol_util > 100`, `annual_inc < 10000 & loan_amnt > 5000`, `open_acc > 40`) with an **Isolation Forest** (`n_estimators=200`, `random_state=42`) trained on a 100,000-row sample of `lc_train.csv` using 8 core features (`loan_amnt` and `annual_inc` log1p-transformed) plus `loan_to_income`. The anomaly threshold is pinned to the 98.5th percentile (`FLAG_RATE = 0.015`) of training scores.

**Related questions:** How was data leakage avoided? How does calibration work?
**Sources:** CreditPilot app (code)
