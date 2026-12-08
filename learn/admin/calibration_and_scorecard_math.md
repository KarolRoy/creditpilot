---
title: Calibration and Scorecard Mathematics
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Calibration and Scorecard Mathematics

## Why does CreditPilot use Platt (sigmoid) calibration instead of isotonic calibration?
Earlier isotonic calibration produced flat probability plateaus at the upper tail—causing different high-risk borrowers to read identically (42.3 percent in an earlier prototype). In `src/lc_train.py`, raw XGBoost probabilities are converted to log-odds `ln(p / (1 - p))` and fitted with `LogisticRegression(C=1e6)` on the validation set (`models/lc_model_calibrated.joblib`). Sigmoid calibration is strictly monotonic with no flat segments, preserving test AUC (`0.6645`) and achieving test Brier score `0.1101` while ensuring riskier profiles always receive strictly higher calibrated probabilities.

## How does CreditPilot convert calibrated default risk into the 300-900 score?
`src/lc_score.py` applies standard log-odds scorecard scaling (`config/score_bands_lc.json`):
`score = anchor_score + (PDO / ln 2) * ln(odds_good / anchor_odds_good)`, clipped to `[300, 900]`, where `odds_good = (1 - risk) / risk`, `anchor_score = 600`, `PDO = 80`, and `anchor_odds_good = 6.570919435317351` (corresponding to the test-set mean predicted risk of ~13.2 percent). Every +80 points doubles the odds of non-default; every -80 points halves them.

## How well calibrated are the six CreditPilot score bands on the test set?
Evaluating `config/score_bands_lc.json` on the 52,599-row test set (`lc_test.csv`) shows close alignment between actual default rates and mean predicted probabilities across all six bands:
- **Excellent** (`>= 750`): 5.1% of loans, 2.3% actual / 2.9% predicted
- **Very good** (`700-749`): 7.5% of loans, 4.4% actual / 5.1% predicted
- **Good** (`650-699`): 17.0% of loans, 7.7% actual / 7.6% predicted
- **Fair** (`600-649`): 26.9% of loans, 11.0% actual / 11.1% predicted
- **Poor** (`550-599`): 25.8% of loans, 16.4% actual / 15.9% predicted
- **Very poor** (`300-549`): 17.7% of loans, 23.8% actual / 24.3% predicted

## How is Expected Loss (LGD) calculated?
`lc_engine.average_loss_fraction()` computes empirical Loss Given Default (LGD) from defaulted loans (`default == 1`) in `lc_test.csv` as `mean(-profit / loan_amnt)`. Expected loss for any scored application is `pd_cal * loan_amnt * lgd`.

**Related questions:** How accurate is the CreditPilot model? What is the model architecture?
**Sources:** CreditPilot app (code)
