---
title: Dataset Scope and Data Limitations
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Dataset Scope and Data Limitations

## What selection bias exists from using Lending Club accepted loans only?
Because `data/raw/lendingclub/accepted.csv` contains only loans that Lending Club approved and funded, rejected applicants—who typically carry higher default risk, severe recent delinquencies, or lower credit scores—are absent from training and evaluation. Consequently, the model cannot observe how very low-FICO or heavily delinquent rejected profiles behave, and its predictions reflect conditional risk among previously accepted US peer-to-peer borrowers rather than the general population.

## Why is the training FICO range restricted to 662-847.5?
In `data/clean/lc_clean.csv`, `fico` (computed as the midpoint of `fico_range_low` and `fico_range_high`) spans **662.0 to 847.5**, with a training median of **687.0**. Lending Club largely required borrowers to meet a ~660 minimum FICO floor during 2013-2014. That is why `app.py` restricts Borrower FICO entry to `660-850` (or `0` for unknown), whereas Lender **Applicant review** and **Batch upload** allow `300-850` with the caveat that scores below `660` extrapolate outside training support.

## What geographic, temporal, and product biases exist in the data?
The dataset covers **US borrowers**, **US dollars (USD)**, **36-month unsecured personal loans**, and **2013-2014** originations only. Macroeconomic conditions (unemployment, inflation, interest rate cycles) and underwriting standards from 2013-2014 differ materially from current markets. Additionally, Lending Club patterns do not generalize to 60-month loans, secured mortgages, commercial loans, or non-US credit systems such as Indian CIBIL scores in rupees.

## What happened to the legacy GiveMeSomeCredit pipeline?
Earlier prototype files remain in the repository (`src/data_prep.py`, `src/train_models.py`, `src/engine.py`, `src/scoring.py`, `src/calibrate.py`, `src/modules/score.py`, `src/modules/explain.py`, `src/modules/advice.py`, `config/features.json`, `config/score_bands.json`, and `models/risk_model*.joblib`) using the GiveMeSomeCredit dataset and INR placeholders. None of those legacy modules are registered in `src/registry.py`; the live application runs entirely on the Lending Club (`lc_*`) pipeline.

**Related questions:** Why is the AUC around 0.66? How does calibration work?
**Sources:** CreditPilot app (code)
