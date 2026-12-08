---
title: Model Accuracy, Calibration Metrics, and AUC
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Model Accuracy, Calibration Metrics, and AUC

## How accurate is the CreditPilot model on the held-out test set?
On the 52,599-row test set (`data/clean/lc_test.csv`), the calibrated XGBoost model achieves **test AUC 0.6645**, **PR-AUC 0.2196**, and **Brier score 0.1101** (validation AUC 0.6631). By comparison, Logistic Regression reaches test AUC **0.6512** (PR-AUC 0.2098, Brier 0.1108) and the Decision Tree reaches test AUC **0.6275** (PR-AUC 0.1871, Brier 0.1120). At the 15 percent approval risk cutoff, XGBoost yields accuracy **0.670**, balanced accuracy **0.612**, precision **0.208**, recall **0.534**, and F1 **0.299**, while its riskiest 10 percent decile captures **20.1 percent** of all defaulters.

## Why is the test AUC only about 0.66?
Three deliberate design and dataset constraints limit AUC to ~0.66: (1) Lending Club's `accepted.csv` contains **accepted loans only**—the riskiest applicants were already screened out before funding; (2) the **FICO range is narrow** (`662.0` to `847.5` in `lc_clean.csv`); and (3) post-application and lender-verdict columns (`int_rate`, `grade`, `installment`, and payment recovery columns) are **deliberately excluded** to prevent leakage. Keeping leakage columns would artificially inflate AUC while breaking real pre-approval scoring.

## What does AUC 0.6645 mean in plain technical terms?
ROC-AUC measures ranking ability across all thresholds: an AUC of `0.6645` means that if you pick one random defaulting loan and one random fully paid loan from the test set, the model assigns a higher predicted default probability to the defaulter **66.45 percent** of the time. An AUC of `0.50` equals random guessing, while `1.00` would represent perfect separation.

## Why is raw classification accuracy misleading on this dataset?
In `lc_clean.csv` and `lc_test.csv`, only **13.19 percent** of loans default, meaning **86.81 percent** are fully paid. A trivial dummy classifier that predicts "nobody ever defaults" would score **0.868 accuracy** while catching zero defaulters (`recall = 0.0`). That class imbalance is why `src/lc_train.py` reports ROC-AUC, PR-AUC, Brier score, balanced accuracy, precision, recall, F1, and top-decile capture (`top10pct_catches`) alongside accuracy.

## Can calibrated risks at the top end be trusted equally?
In `models/lc_metrics.json` and `lc_test.csv`, the highest calibrated default risk observed in the 52,599-row test set is **65.28 percent** (note that an earlier training run cited 55.9 percent before the extra features were added). Predicted default probabilities significantly above ~65 percent represent out-of-sample extrapolation where historical test observations are sparse, so extreme upper-tail percentages should be treated cautiously.

**Related questions:** Why were int_rate, grade, installment, and payment columns excluded? How does Platt sigmoid calibration work?
**Sources:** CreditPilot app (code)
