---
title: Admin and Examiner FAQ
roles: [admin]
category: faq
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Admin and Examiner FAQ

## Why did CreditPilot switch from GiveMeSomeCredit to Lending Club data?
The earlier prototype (`src/data_prep.py`, `src/train_models.py`) used Kaggle's GiveMeSomeCredit dataset with an artificial `INR_PER_MODEL_UNIT = 20` currency scaling assumption and no loan purpose or requested loan amount. Switching to Lending Club (`lc_data_prep.py`, `lc_train.py`) gave the app real loan amounts, loan purposes, DTI, card utilization, FICO scores, and realized loan profits in USD—enabling both borrower scenario simulation and lender portfolio profit curves.

## Why is AUC 0.6645 acceptable for this specific Lending Club benchmark?
Because `accepted.csv` already excludes rejected high-risk applicants, restricts FICO to 662-847.5, and removes leakage columns (`int_rate`, `grade`, `installment`, post-origination payments), ~0.66-0.67 AUC is the realistic ceiling of pre-origination discrimination on this dataset. Crucially, the top 10 percent riskiest borrowers still capture 20.1 percent of all defaults (over 2x random lift), and band calibration matches actual default rates within ~0.1 to 0.7 percentage points.

## How can an examiner verify zero data leakage in the training pipeline?
Inspect `src/lc_data_prep.py` and `src/lc_train.py`: (1) `int_rate`, `grade`, `installment`, and payment columns are omitted from `NUM` and `CAT`; (2) `train_test_split` runs before computing `columns`, `medians`, and `cat_defaults`; (3) Platt calibration is fitted strictly on `valid`, not `train`; and (4) `test` (`52,599` rows) is scored once at the end.

## Why does the model use 8 monotonic constraints instead of unconstrained XGBoost?
Without monotonic constraints, tree splits on noisy pockets of data can occasionally assign lower default risk when `revol_util` or `dti` rises—breaking the **Improve** simulator (`borrower_improve.py`) where paying down card debt must never hurt a borrower's score. Pinning `+1` on risk-increasing features and `-1` on `annual_inc` and `fico` guarantees economically coherent responses.

## How can an admin rebuild the RAG index from scratch?
Run `venv\Scripts\python.exe ingest.py --rebuild` (or `python ingest.py --rebuild` inside the activated virtual environment) from the project root in Windows Command Prompt. It clears the old index under `models\chatbot\`, parses all markdown files in `learn\`, validates front matter, generates chunks and embeddings, and writes a fresh `models\chatbot\index.joblib`.

## Why are borrowers prevented from retrieving Admin chunks even if they ask about AUC?
CreditPilot enforces pre-retrieval metadata filtering in `src/chatbot/rag.py`: `borrower` queries only search `common` + `borrower` chunks. Even if a borrower asks "Why is the AUC only 0.66?", no `admin` chunk can enter the retrieval pool or LLM context, so the similarity threshold returns the polite borrower fallback instead of leaking technical metrics.

**Related questions:** How is the RAG system designed? Why were int_rate and grade excluded?
**Sources:** CreditPilot app (code)
