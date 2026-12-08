---
title: Lender Overview of CreditPilot
roles: [lender, admin]
category: app-guide
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Lender Overview of CreditPilot

## What pages are available in Lender mode?
When you select **Lender** in the top bar, the left sidebar provides seven pages: **Applications** (a 100-loan sample queue from historical Lending Club records), **Applicant review** (a detailed single-applicant underwriting workspace), **Batch upload** (a 6-step CSV bulk scoring pipeline), **Red flags** (an unusual-application screening tool), **Risk grades** (portfolio metrics across Grades A through E), **Portfolio insights** (three tabs covering Overview, Cut-off and profit, and Risk bands and segments), and **Ask CreditPilot**.

## How do Applications and Applicant review work together?
**Applications** displays a 100-loan historical sample queue labeled with `Demo data`, showing pending counts, approved counts, average default risk, risk badges (Low, Medium, High), and suggested decisions. Clicking any row in the **Applications** table automatically copies that applicant's details into **Applicant review** and opens their risk assessment, expected loss, factor breakdown, and decision-logging box. You can also enter a brand-new applicant manually on **Applicant review** at any time.

## What extra credit details can a lender enter on Applicant review?
In addition to the 10 core application inputs (loan amount, annual income, DTI, card use, loan purpose, FICO score, open accounts, late payments in last 2 years, years employed, and home ownership), **Applicant review** includes an optional **More credit details** expander. There you can enter credit enquiries in the last 6 months, public records, revolving card balance ($), total credit accounts ever opened, credit history length in years, and income verification status (`Not Verified`, `Source Verified`, or `Verified`). Blanks use typical historical values.

## How are lender decisions and notes stored?
When you choose **Approve**, **Send to review**, or **Decline** in **Applicant review**—or update a review status in **Red flags**—you must enter a decision note and click **Confirm decision**. Decisions and decision history are recorded only in your current browser session (`st.session_state`), so refreshing or closing the app clears them. On **Applications**, the Pending and Approved counters reflect those live session decisions.

## What is the difference between Risk grades and Portfolio insights?
**Risk grades** groups historical test loans into five policy grades (**A** through **E**) using cutoffs defined in `config/risk_grades.json` (up to 7%, 11%, 15%, 20%, and above 20% predicted default risk) and checks whether actual defaults rise monotonically from A to E. **Portfolio insights** provides three analytical tabs: **Overview** (loan-purpose comparison), **Cut-off and profit** (an interactive slider showing how changing the approval risk cutoff moves total historical profit), and **Risk bands and segments** (decile risk bands 1-10 plus Income, Card use, and DTI segments).

**Related questions:** How do I use Batch upload and Red flags? How should I read a score and risk band?
**Sources:** CreditPilot app (code)
