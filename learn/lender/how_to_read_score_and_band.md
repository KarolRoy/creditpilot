---
title: How to Read a Score, Risk Band, and Grade
roles: [lender, admin]
category: how-to
source: https://www.myfico.com/credit-education/credit-scores/how-lenders-use-credit-scores | CreditPilot app (code)
last_reviewed: 2026-12-04
---

# How to Read a Score, Risk Band, and Grade

## How are Default Risk, Risk Band, and Risk Grade related in CreditPilot?
CreditPilot expresses the same risk estimate in complementary ways depending on the page. **Default risk (%)** is the calibrated probability that a similar 36-month loan defaults. On **Applicant review**, the **Predicted risk** badge (**Low**, **Medium**, or **High**) and the **Suggested decision** (**Approve**, **Send to review**, **Decline**) come directly from the **Approve if default risk is at most (%)** and **Decline if default risk is above (%)** rules you set (15 percent and 25 percent by default). Separately, **Risk grades** assigns Grades **A** to **E** (up to 7%, 11%, 15%, 20%, and >20% risk), and the Borrower-side scorecard maps risk onto the 300-900 **Excellent** through **Very poor** bands.

## What does Expected Loss mean on Applicant review and Batch upload?
Expected loss estimates the dollar loss to plan for across similar loans, calculated as: `Default risk x Loan amount x Average loss fraction`. On historical Lending Club defaults, the lender lost a large share of principal after accounting for recoveries (the exact historical loss percentage is shown directly under the metric on **Applicant review** and **Batch upload**). For example, if a $12,000 loan has a 10 percent default risk and average loss given default is about 60 percent, expected loss is roughly `$12,000 x 0.10 x 0.60 = $720`. Pricing and capital reserves must cover expected loss plus operating costs.

## Should a loan officer treat a risk band or suggested decision as automatic?
No. Every CreditPilot screen emphasizes that the model provides a **suggestion**, never a final automated verdict. Two borrowers with the exact same 14 percent default risk can present completely different real-world creditworthiness once you inspect verified pay stubs, unstable contract employment, recent cash-flow drops, or collateral. Use **Low / Approve** as a fast triage signal for standard verification, **Medium / Review** for deeper manual underwriting, and **High / Decline** only after human review confirms the risk.

## Why can a higher-risk loan still look profitable on Cut-off and profit?
On the **Portfolio insights -> Cut-off and profit** tab, you may notice that tighter cutoffs sometimes earn less total historical profit than looser cutoffs. That is because in the historical Lending Club portfolio, riskier loans were charged higher interest rates—so interest collected from borrowers who repaid offset defaults among the rest. That pattern only holds when interest pricing matches risk and funding capital is unconstrained; if your institution caps rates or faces strict loss limits, high-risk segments can quickly turn unprofitable.

**Related questions:** What are this score's limits for lenders? How do lenders use FICO scores?
**Sources:** https://www.myfico.com/credit-education/credit-scores/how-lenders-use-credit-scores ; CreditPilot app (code)
