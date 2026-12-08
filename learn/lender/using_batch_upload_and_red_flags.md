---
title: Using Batch Upload, Red Flags, and Portfolio Insights
roles: [lender, admin]
category: app-guide
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Using Batch Upload, Red Flags, and Portfolio Insights

## How does the 6-step Batch upload workflow work?
**Batch upload** scores CSV files of up to 100,000 loan applications in six clear steps: **1 Upload** (download a 204-row sample file with 4 bad rows or a blank template, set your Approve and Decline risk thresholds, and upload your CSV), **2 Preview** (inspect the first 5 rows and verify required/optional columns), **3 Check** (count valid vs invalid rows and download problem rows with error reasons), **4 Assess** (score all valid rows in chunks of 5,000), **5 Results** (filter by Approve, Review, Decline, or Invalid row and inspect total expected loss), and **6 Export** (download `batch_results.csv`).

## Which columns are required vs optional in Batch upload?
Five columns are **required** (matched case-insensitively): `loan_amnt`, `annual_inc`, `fico`, `purpose`, and `home_ownership`. Five standard columns are **optional**: `dti`, `revol_util`, `open_acc`, `delinq_2yrs`, and `emp_years`. Six extra optional columns improve accuracy if provided: `inq_last_6mths`, `pub_rec`, `revol_bal`, `total_acc`, `credit_hist_years`, and `verification_status` (`Verified`, `Source Verified`, or `Not Verified`). Any blank optional values are filled with typical training values, and unknown extra columns are safely ignored.

## How does the Red flags page work?
**Red flags** has two sections. At the top, **Check one application** lets you enter 8 numbers (loan amount, yearly income, DTI, card use, open accounts, FICO, late payments, years employed) and immediately see either **No red flags found** or **Refer for review** with exact reasons. Below that, **Past loan file** scans the historical test records, shows how many were referred (~1.5% unusual combination rate plus hard-rule hits), and lists the 15 most unusual applications where you can filter by status (`New`, `Under review`, `Reviewed`), save a review note, or click **Open applicant** to load the case into **Applicant review**.

## What do the five hard rules in Red flags check?
Even before checking unusual combinations, **Red flags** flags any row matching one of five explicit rules: (1) loan amount is more than 75 percent of yearly income, (2) debt-to-income is above 50, (3) card use is above 100 percent, (4) very low income (under $10,000) for a loan over $5,000, or (5) unusually many open accounts (over 40). Any triggered rule adds a plain-English reason so you know immediately why the case was referred.

## How do I use Portfolio insights (Overview, Cut-off and profit, Risk bands and segments)?
Under **Portfolio insights**, **Overview** summarizes the historical test book's loan count, overall default rate, average loan, total and average profit, and actual vs predicted default rate across all 13 loan purposes. **Cut-off and profit** lets you drag an approval cutoff slider from the lowest risk up to the maximum risk to compare approval rate, default rate among approved loans, and realized historical profit against approving everyone or the profit-maximizing cutoff. **Risk bands and segments** breaks the book into 10 equal-sized risk deciles (1 = safest tenth, 10 = riskiest tenth) plus Income, Card use, and DTI segments.

**Related questions:** How do Applications and Applicant review work? What are the score limits for lenders?
**Sources:** CreditPilot app (code)
