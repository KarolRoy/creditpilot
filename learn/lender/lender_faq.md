---
title: Lender Frequently Asked Questions
roles: [lender, admin]
category: faq
source: https://www.myfico.com/credit-education/credit-scores/how-lenders-use-credit-scores | https://files.consumerfinance.gov/f/documents/cfpb_adverse_action_notice_circular_2023-09.pdf | https://www.consumerfinance.gov/rules-policy/regulations/1002/ | CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Lender Frequently Asked Questions

## How should I use the CreditPilot score and default risk in a loan decision?
Use the CreditPilot default risk percentage and suggested decision (**Approve**, **Review**, or **Decline**) as an initial screening aid—never as a standalone yes or no. Combine the estimate with verified income, employment stability, debt-to-income capacity, live credit bureau reports, collateral where applicable, and any triggered red flags before making a credit decision.

## What is the difference between CreditPilot's Risk Grades A-E and the Low/Medium/High badges?
**Risk grades** (`A` through `E`) group loans into five policy pricing/tier buckets based on fixed risk cutoffs in `config/risk_grades.json`: A (up to 7%), B (up to 11%), C (up to 15%), D (up to 20%), and E (above 20%). By contrast, the **Low / Medium / High** risk badges and **Approve / Send to review / Decline** suggestions on **Applications** and **Applicant review** adjust dynamically to the **Approve** and **Decline** percentage thresholds you enter (15% and 25% by default).

## Why does Applicant review show Expected Loss alongside Default Risk?
Default risk alone only tells you how likely a borrower is to miss repayment, not how many dollars are at stake. A 10 percent default risk on a $3,000 loan carries far less dollar exposure than a 10 percent default risk on a $35,000 loan. Expected loss (`Default risk x Loan amount x Average historical loss fraction`) converts probability into expected dollar loss so loan officers can size risk-adjusted pricing and loss reserves.

## Why is the Average loss fraction applied in Expected Loss?
When a borrower defaults on a personal loan, the lender does not always lose 100 percent of the principal—some borrowers make partial payments before defaulting or pay partial recoveries afterward. CreditPilot computes the historical average loss share on defaulted Lending Club test loans (roughly 60 percent of loan principal) and multiplies `Default risk x Loan amount x Average loss fraction` to estimate expected dollar loss.

## How do I change the Approve and Decline cutoffs on Applicant review and Batch upload?
On **Applicant review**, expand **Applicant details and approval rules** and adjust **Approve if default risk is at most (%)** and **Decline if default risk is above (%)** before clicking **Review application**. Note that **Applications** also reads those live session cutoffs (`lcr_approve` and `lcr_decline`) to update its Suggested decisions. **Batch upload** has its own pair of rule boxes in Step 1 (`lc_b_app` and `lc_b_dec`). Make sure the Decline threshold is never set below the Approve threshold.

## What happens if I leave optional fields blank in Applicant review or Batch upload?
If optional fields such as `dti`, `revol_util`, `inq_last_6mths`, `pub_rec`, `revol_bal`, `total_acc`, `credit_hist_years`, or `verification_status` are missing or left blank, CreditPilot fills them with typical (median or most common) values from the historical dataset. In **Batch upload**, Step 3 explicitly counts how many valid rows had blank optional values filled so you know where predictions rely on defaults.

## Can an Invalid row in Batch upload still be exported?
Yes. **Batch upload** keeps every uploaded row in the final results table and exported `batch_results.csv`. Rows that fail validation (for example, FICO outside 300-850, loan amount <= $0, income <= $0, unknown loan purpose, or negative late payments) are skipped during scoring, marked `Invalid row` in the **Decision** column, and given a plain-English reason in the **Note** column so your team can fix and re-upload them.

## What is the maximum number of rows Batch upload supports?
**Batch upload** processes up to **100,000 rows** per uploaded CSV file, scoring valid rows in chunks of 5,000 with a live progress bar. If a file has more than 100,000 rows, a warning appears and only the first 100,000 rows are evaluated.

## Why does Applications only show 100 loans?
The **Applications** queue loads a fixed, reproducible 100-row sample (`random_state=7`) from the historical Lending Club test records so loan officers have a fast, realistic demo queue to click through without waiting for tens of thousands of rows to render in the browser. It is clearly badged `Demo data`, not live customer traffic.

## What does "Refer for review" mean on Red flags?
A flag on **Red flags** means an application either crossed one of five hard policy rules (such as loan > 75% of income, DTI > 50, card use > 100%, income < $10k with loan > $5k, or > 40 open accounts) or had an unusual combination of numbers compared with typical past loans. It means a human reviewer should inspect documents—it is NEVER proof of fraud or automatic reason to decline.

## Why do some high-income applicants get flagged on Red flags?
The unusual-combination check looks for profiles that sit far outside normal historical patterns. Because very few borrowers in the historical Lending Club dataset had extreme incomes (like $500,000+) or unusual ratios, a wealthy, low-risk applicant can still trigger a flag. As the page caption notes, unusual does not mean risky—check the flag reason and pair it with the default risk estimate.

## Why does the Cut-off and profit curve sometimes peak near the highest risk cutoff?
On **Portfolio insights -> Cut-off and profit**, profit is calculated from actual historical repayments minus loan amounts. Because riskier loans in the Lending Club dataset carried much higher interest rates, interest earned from risky borrowers who repaid often outweighed losses from those who defaulted—assuming unlimited funding capital. In real lending with rate caps, funding limits, or recession stress, tighter cutoffs protect capital far better.

## Why do small loan purposes like "wedding" or "renewable energy" look erratic on Overview?
On **Portfolio insights -> Overview**, the bar chart compares actual vs predicted default rates across all 13 loan purposes. Purposes with very few loans in the historical test sample (like `wedding` or `renewable_energy`) have tiny sample sizes, so random variation makes their single-group default rate bounce more than large categories like `debt_consolidation` or `credit_card`.

## What is the difference between a FICO score and CreditPilot's risk estimate for a lender?
An official FICO score summarizes only credit bureau report behavior (payment history, utilization, history length, new credit, mix) on a 300-850 scale. CreditPilot combines an applicant's FICO score with income, DTI, loan amount, employment years, home ownership, and loan purpose to estimate 36-month default probability on a historical personal loan dataset. Real lenders use bureau scores AND affordability underwriting together.

## What FICO version do mortgage lenders typically use?
Traditional US conforming mortgage underwriting (Fannie Mae and Freddie Mac) has long used classic bureau-specific FICO versions: **FICO Score 2** (Experian), **FICO Score 4** (TransUnion), and **FICO Score 5** (Equifax), though federal housing regulators have approved transitioning toward modernized models such as **FICO Score 10T** and **VantageScore 4.0**. Always follow your secondary-market investor's current selling guide.

## How does the mortgage middle-score rule work for joint applicants?
When two borrowers apply together for a mortgage and each has three bureau scores, the lender takes the **middle score** for Applicant A and the **middle score** for Applicant B, then uses the **lower of those two middle scores** as the representative qualifying score for the loan. If a borrower only has two scores, the lower of the two is used.

## Why do lenders use different score cutoffs for credit cards vs auto loans vs mortgages?
Secured loans (like auto loans and mortgages) have physical collateral the lender can repossess or foreclose if the borrower defaults, whereas unsecured credit cards and personal loans have no collateral. Because loss severity, loan size, and interest margins differ dramatically across products, each lender sets product-specific score cutoffs and pricing tiers.

## When is a lender legally required to send an adverse action notice?
Under Regulation B (ECOA), a lender must send an adverse action notice whenever it declines a credit application, terminates an existing account, makes an unfavorable change to account terms, refuses a credit limit increase, or makes a counteroffer that the applicant does not accept. Under the FCRA, a notice is also required whenever a credit report or third-party consumer report contributed in whole or in part to an adverse decision.

## Can a lender satisfy Regulation B by saying "Credit score below minimum"?
Only if a low credit score was genuinely one of the specific principal reasons driving the denial—and even then, if multiple factors caused the score to be low or other underwriting rules failed, the lender must give clear, specific principal reasons (such as high revolving utilization or recent delinquencies). Under CFPB Circular 2023-03, vague statements like "failed internal model" or ill-fitting preset checklist items violate ECOA when using complex algorithms.

## How many reasons should appear on an adverse action notice?
Regulation B commentary explains that stating up to **four** specific principal reasons is normally sufficient to tell the applicant why the decision went against them. Giving more than four is rarely helpful unless more than four factors genuinely carried comparable weight, while giving just one reason when several mattered can be misleading.

## What must the FCRA portion of an adverse action notice include?
When a credit bureau report is used in an adverse decision, FCRA requires telling the consumer: (1) the name, address, and toll-free telephone number of the credit reporting agency that supplied the report, (2) that the agency did not make the credit decision and cannot explain why it happened, (3) the consumer's right to get a free copy of that credit report within **60 days**, and (4) the consumer's right to dispute inaccurate or incomplete information with the agency. If a credit score was used, the score itself and up to four key score factors must also be disclosed.

## Are lenders allowed to use age or marital status in credit decisions?
Under ECOA / Regulation B, lenders cannot discriminate based on age (for adults able to contract) or marital status. A narrow exception allows an empirically derived, demonstrably and statistically sound credit scoring system to consider age only if elderly applicants (age 62 or older) are never assigned a negative value compared with younger applicants. In practice, CreditPilot excludes age and marital status completely.

## Can a lender ask about public assistance income?
Under ECOA, a lender cannot refuse to consider reliable public assistance income (such as Social Security, disability, or housing vouchers) or penalize an applicant because part of their income comes from public assistance. Lenders may evaluate the amount and likely continuance of that income using the same objective standards applied to wages or salary.

## What is disparate treatment vs disparate impact in fair lending?
**Disparate treatment** occurs when a lender openly treats an applicant differently because of a protected trait (like race, sex, or religion). **Disparate impact** occurs when a lender uses a seemingly neutral policy or variable (for example, a minimum loan size or zip-code restriction) that disproportionately excludes a protected group without a legitimate, well-documented business necessity that cannot be achieved with a less discriminatory alternative.

## How do Risk bands 1-10 in Portfolio insights differ from Risk grades A-E?
**Risk grades A-E** use fixed percentage risk cutoffs (`<=7%`, `<=11%`, `<=15%`, `<=20%`, `>20%`), so the number of loans in each grade varies depending on portfolio quality. **Risk bands 1-10** in **Portfolio insights** split the portfolio into 10 equal-sized deciles (`pd.qcut`), each containing roughly 10 percent of the loans from safest (Band 1) to riskiest (Band 10).

## Why should a lender verify `verification_status` rather than trusting stated income?
In self-reported loan applications, unverified income can be overstated intentionally or by misunderstanding gross vs net pay. Real lenders verify pay stubs, W-2s, or bank deposits—especially for higher-risk loans, large loan amounts, or applicants flagged for unusual loan-to-income ratios—so affordability calculations reflect real cash flow.

## What happens if I enter a FICO score below 660 in Applicant review or Batch upload?
Unlike the Borrower form (which enforces 660-850), **Applicant review** and **Batch upload** allow FICO inputs anywhere from 300 to 850 so lenders can test lower-score files. However, keep in mind that the underlying Lending Club training data only covered FICO scores from 662 to 847.5, so predictions below 660 extrapolate beyond the data the model observed.

## Does CreditPilot enforce an automatic decline if a Red flag triggers?
No. **Red flags** never blocks scoring or forces a decline. It strictly marks a case as **Refer for review** so a loan officer checks documents and context before confirming a final decision.

## Where are Risk grades and Approve/Decline defaults configured?
Default approval/decline thresholds (`15%` and `25%`) live in `config/business_rules.json`, and Risk Grade A-E cutoffs live in `config/risk_grades.json`. On **Applicant review** and **Batch upload**, loan officers can adjust the Approve and Decline cutoffs directly in the UI for their current session.

## Why can't CreditPilot replace a full underwriting policy?
CreditPilot does not check identity/KYC, fraud databases, income documentation, bank transaction cash flow, existing non-bureau obligations, collateral valuation, macroeconomic shifts, or regulatory compliance workflows. It is a transparent educational risk-scoring and triage demonstrator, not a production loan origination system.

## How do I log a manual override of the model's suggestion on Applicant review?
Click whichever decision button you choose (**Approve**, **Send to review**, or **Decline**)—the model's suggestion is highlighted in green, while the others remain secondary buttons—edit the **Decision note** to explain why you are overriding the suggestion, and click **Confirm decision**. The override and timestamp are saved in the session's **Decision history** and reflected on **Applications**.

## Why does Applicant review highlight one decision button as primary?
**Applicant review** highlights the button matching the model's current **Suggestion** (Approve, Send to review, or Decline) so you can see the rule-based recommendation at a glance, while still requiring you to click a button, write or review the note, and click **Confirm decision** so no decision happens without human sign-off.

## What does "Return on money lent" mean in Risk grades and Risk bands?
**Return on money lent** equals `Total profit / Total amount lent` across the historical loans in that grade or band. For example, if $1,000,000 was lent in Grade B and net historical profit (repayments + recoveries minus principal lent) was $80,000, the return on money lent is 8.0 percent over those 36-month loans.

## How should a lender interpret `purpose` in Applicant review?
Loan purpose reflects historical default differences across borrowing reasons in the Lending Club dataset—for example, `small_business` loans defaulted more often than `credit_card` or `car` loans in 2013-2014. A higher-risk purpose is never a reason to auto-decline by itself, but it signals the underwriter to verify cash flow and repayment plans more closely.

## What if an applicant's `dti` and `revol_util` are both high?
When both DTI and revolving card utilization are elevated, the applicant faces pressure from both heavy monthly debt service and maxed-out credit lines. If they are applying for `debt_consolidation`, verify whether the new loan will actually pay off and close/zero out the cards or simply layer new installment debt on top of existing balances.

## Why is `open_acc > 40` a hard rule in Red flags?
Having more than 40 simultaneously open credit accounts is rare in consumer lending and may indicate data entry errors (such as entering total historical accounts or an account balance by mistake) or unusually fragmented credit lines worth verifying manually.

## Why is `revol_util > 100` a hard rule in Red flags?
Revolving utilization above 100 percent means the applicant's credit card balance exceeds their reported credit limit (due to over-limit fees, accrued interest, or a recent limit cut), or indicates a data-entry typo. Either way, it warrants manual inspection before approving new credit.

## How does Batch upload handle column name capitalization or extra columns?
**Batch upload** normalizes all uploaded CSV column headers by trimming whitespace and converting to lowercase (so `Loan_Amnt` or ` FICO ` still matches). Any extra columns in your CSV that are not part of the model—such as an internal `application_id`—are safely preserved in the exported results table and flagged under "Not used (not part of the model)" during Step 2.

## Can a lender download a sample CSV to test Batch upload format?
Yes. In Step 1 of **Batch upload**, click **Download a sample file** for 204 historical rows (including 4 intentionally invalid rows so you can see validation errors in action) or **Download a blank template** for a clean 1-row starter CSV with all required and optional headers.

## What does "No applicant reviewed yet" mean on Applicant review?
If you open **Applicant review** directly before clicking a row in **Applications** or submitting the form, the results area at the top shows an info box. Either pick an applicant from **Applications** or expand **Applicant details and approval rules** below and click **Review application**.

## How do I clear or reset session decisions in Lender mode?
Because **Applicant review** decisions and **Red flags** review notes live in `st.session_state` with no permanent database, reloading the browser tab (F5) resets all session decisions, notes, and queue counters cleanly back to `Pending` / `New`.

## What happens if a lender asks Ask CreditPilot about internal model metrics or training splits?
In Lender mode, **Ask CreditPilot** keeps answers focused on responsible underwriting, app usage, FICO concepts, score limits, and fair-lending/adverse-action compliance—it does not surface internal technical training documentation reserved for Admin mode.

**Related questions:** How do I use Applicant review explanations? What is adverse action under ECOA? What are the score limits for lenders?
**Sources:** https://www.myfico.com/credit-education/credit-scores/how-lenders-use-credit-scores ; https://files.consumerfinance.gov/f/documents/cfpb_adverse_action_notice_circular_2023-09.pdf ; https://www.consumerfinance.gov/rules-policy/regulations/1002/ ; CreditPilot app (code)
