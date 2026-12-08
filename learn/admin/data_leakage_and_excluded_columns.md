---
title: Data Leakage Prevention and Excluded Columns
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Data Leakage Prevention and Excluded Columns

## Why were int_rate, grade, and installment excluded from model features?
In Lending Club's `accepted.csv`, `int_rate` (interest rate), `grade` (Lending Club's internal risk grade), and `installment` (monthly payment derived from `loan_amnt`, `term`, and `int_rate`) are assigned **after** Lending Club's own underwriting model evaluates the borrower. Including `int_rate`, `grade`, or `installment` as input features would leak the original lender's internal risk verdict back into CreditPilot—producing an unrealistically high AUC on historical data while failing for a new borrower who does not yet have a lender-assigned rate or grade.

## Why were payment and recovery columns excluded from features?
Columns such as `total_rec_prncp`, `total_rec_int`, `recoveries`, and `collection_recovery_fee` record cash flows that occur **after** the loan is issued and either repays or defaults. Using post-origination outcome fields as predictors is classic target leakage. In `src/lc_data_prep.py`, those payment columns are used strictly to compute historical `profit` (`total_rec_prncp + total_rec_int + recoveries - collection_recovery_fee - loan_amnt`) for Lender portfolio analytics (`Risk grades`, `Cut-off and profit`, `Risk bands and segments`) and average LGD, never as model inputs.

## How was data leakage avoided in the training pipeline?
In `src/lc_train.py`, data leakage is avoided by splitting the dataset first (`60%` train, `20%` valid, `20%` test) before any imputation or encoding metadata is computed. One-hot column lists (`columns`), numeric medians (`medians`), and categorical modes (`cat_defaults`) saved to `models/lc_prep_params.json` are derived exclusively from `train`. Furthermore, the Platt sigmoid calibrator is fitted on the validation set (`valid`) rather than training predictions, and the best-F1 reference threshold is selected on `valid` before evaluating once on `test`.

## What happens to the 6 optional credit fields in Borrower vs Lender mode?
The active XGBoost model uses 6 additional application-time fields (`inq_last_6mths`, `pub_rec`, `revol_bal`, `total_acc`, `credit_hist_years`, `verification_status`) that do not cause leakage because a lender knows them at application time. To keep the Borrower guided form short, `app.py` collects only the 10 core fields and lets `lc_engine.make_row()` fill those 6 optional fields with training medians/modes, while Lender **Applicant review** and **Batch upload** let underwriters supply them explicitly.

**Related questions:** What is the model architecture? What are the data limitations?
**Sources:** CreditPilot app (code)
