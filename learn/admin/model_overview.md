---
title: Model Architecture and Training Pipeline
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Model Architecture and Training Pipeline

## What dataset and target variable does the active CreditPilot model use?
The active CreditPilot pipeline (`src/lc_data_prep.py` and `src/lc_train.py`) uses `data/raw/lendingclub/accepted.csv`, filtered to completed 36-month Lending Club loans issued in `2013` and `2014` with `loan_status` in `["Fully Paid", "Charged Off"]`. The binary target `default` equals `1` for `Charged Off` and `0` for `Fully Paid`. After removing invalid income/loan rows and clipping `revol_util` to `[0, 150]`, `data/clean/lc_clean.csv` contains **262,992 rows** with a **13.19 percent** overall default rate.

## How are train, validation, and test splits constructed?
`src/lc_train.py` uses a stratified **60 / 20 / 20** split with `random_state=42`: **157,795** training rows (`lc_train.csv`), **52,598** validation rows (`lc_valid.csv`), and **52,599** test rows (`lc_test.csv`). All preprocessing statistics—13 numeric medians (`medians`) and 3 categorical modes (`cat_defaults`) stored in `models/lc_prep_params.json`—are computed strictly from the training split to prevent validation or test leakage.

## Which features and one-hot columns are used by the model?
The model consumes **16 raw application-time features** (`13` numeric + `3` categorical), expanded via `pd.get_dummies` into **33 model columns**:
- **13 numeric features:** `loan_amnt`, `annual_inc`, `dti`, `revol_util`, `open_acc`, `fico`, `delinq_2yrs`, `emp_years`, `inq_last_6mths`, `pub_rec`, `revol_bal`, `total_acc`, `credit_hist_years`.
- **3 categorical features:** `purpose` (13 dummy columns), `home_ownership` (4 dummy columns: `ANY`, `MORTGAGE`, `OWN`, `RENT`), and `verification_status` (3 dummy columns: `Not Verified`, `Source Verified`, `Verified`).

## Which algorithm and hyperparameters are used in production?
The primary model (`models/lc_model.joblib`) is an `XGBClassifier` trained with `n_estimators=600`, `max_depth=5`, `learning_rate=0.03`, `subsample=0.8`, `colsample_bytree=0.8`, `min_child_weight=20`, `eval_metric="logloss"`, `tree_method="hist"`, and `random_state=42`. Two baseline models—a `StandardScaler` + `LogisticRegression(max_iter=1000)` pipeline (`lc_logreg.joblib`) and a `DecisionTreeClassifier(max_depth=5, min_samples_leaf=500)` (`lc_tree.joblib`)—are also trained for benchmarking.

## How do monotonic constraints keep the XGBoost model sensible?
`src/lc_train.py` enforces **8 monotonic constraints** (`monotone_constraints`) on the XGBoost trees: `+1` (predicted default risk must never fall as the feature increases) on `loan_amnt`, `dti`, `revol_util`, `delinq_2yrs`, `inq_last_6mths`, and `pub_rec`; and `-1` (predicted default risk must never rise as the feature increases) on `annual_inc` and `fico`. This guarantees that improving card utilization, lowering DTI, or lowering loan amount on the **Improve** page never paradoxically increases predicted risk.

**Related questions:** Why is the AUC around 0.66? How was data leakage prevented? How does calibration work?
**Sources:** CreditPilot app (code)
