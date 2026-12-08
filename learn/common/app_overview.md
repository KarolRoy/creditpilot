---
title: CreditPilot App Overview
roles: [borrower, lender, admin]
category: app-guide
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# CreditPilot App Overview

## What is CreditPilot?
CreditPilot is an educational credit-risk exploration app built with Streamlit. It helps borrowers estimate how a US-style loan risk model views their profile, see which financial details push estimated risk up or down, test what-if improvements, and screen suspicious loan offers for scam warning signs. It also gives lenders a demo workspace to review sample historical loan records, score individual or CSV batch applications, check red flags, and explore portfolio risk grades and profit curves.

## What modes and pages does CreditPilot have?
The top bar lets you switch between Borrower mode and Lender mode (and Admin view if enabled for system oversight). In Borrower mode, the sidebar shows Home (guided 3-step assessment), Score, Why this score, Improve (scenario sliders, Goal mode, step-by-step tables), Scam checker, and Ask CreditPilot, while the top-right Menu holds History for comparing session assessments. In Lender mode, the sidebar shows Applications (100 historical demo records), Applicant review, Batch upload, Red flags, Risk grades, Portfolio insights, and Ask CreditPilot.

## What is CreditPilot NOT?
CreditPilot is NOT a bank, NOT a credit bureau, NOT an official FICO score, and NOT an Indian CIBIL score. It does not pull your live credit report, verify your identity, or submit real loan applications. Because it is built on historical US Lending Club 36-month loans from 2013 and 2014 in US dollars, its numbers reflect past US peer-to-peer lending patterns rather than current local bank underwriting in any country. Use it only to learn and prepare before speaking with a real lender.

## Is CreditPilot financial or legal advice?
No. CreditPilot provides educational estimates only—never personal financial, credit, or legal advice. The suggested decisions (Approve, Review, Decline) come from sample risk thresholds (15 percent and 25 percent by default), not any real bank's binding policy. The model has modest predictive power and cannot see your full credit report, savings, or real-world circumstances, so it can never guarantee loan approval, rejection, or an interest rate. Always verify terms with a licensed lender or qualified advisor.

## Does CreditPilot support currencies other than US dollars?
No. All loan amounts, yearly incomes, card balances, and expected loss figures in CreditPilot are in US dollars ($). If your income or loan is in another currency, entering raw numbers without converting them to US dollars will distort the comparison against the model's historical US dollar profiles. Even after converting, remember that US Lending Club borrower profiles from 2013-2014 may not reflect lending conditions or income levels in other countries.

**Related questions:** What data does CreditPilot store? What are the score bands in CreditPilot?
**Sources:** CreditPilot app (code)
