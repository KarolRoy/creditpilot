---
title: Using Why This Score as a Lender
roles: [lender, admin]
category: app-guide
source: https://files.consumerfinance.gov/f/documents/cfpb_adverse_action_notice_circular_2023-09.pdf | CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Using Why This Score as a Lender

## How do I read "Why the model predicted this" on Applicant review?
Under **Why the model predicted this**, **Applicant review** splits the biggest drivers into **Pushed the risk up** (top 3) and **Pushed the risk down** (top 3), followed by a horizontal bar chart of up to 8 inputs. Red bars pointing right raised predicted default risk relative to the model's baseline; green bars pointing left lowered predicted risk. Numeric features also display the applicant's entered number in parentheses—such as `Debt-to-income (28)` or `FICO score (680)`—so you can see immediately which values moved the estimate.

## How do factor explanations help with manual review decisions?
When an applicant lands in **Review** (between your approve and decline cutoffs) or **Decline**, the factor chart tells you where to focus manual verification. For instance, if **Card use (88%)** and **Debt-to-income (32%)** pushed risk up, you might check whether the loan is truly consolidating those cards (which reduces revolving debt) or adding new debt on top. If **Annual income** or **Years employed** drove the concern, checking pay stubs and employment stability is the right follow-up.

## How does Applicant review help document a decision note?
**Applicant review** pre-populates the **Decision note** box with the suggested decision, default risk, expected loss, and the top three factors that raised or lowered risk. As a loan officer, you should edit that note to record what you actually verified—for example, income documents checked, exceptions granted, or specific reasons for declining or overriding the suggestion. Clear, factual notes support auditability and consistent underwriting.

## Can I copy CreditPilot's bar chart labels directly onto a legal adverse action notice?
Not automatically without reviewing them carefully. While CreditPilot highlights the specific applicant inputs driving the score, a real lender sending a legal adverse action notice under Regulation B (ECOA) must verify that the stated principal reasons accurately reflect the lender's full underwriting decision—including any policy overlays, income verification failures, or external bureau rules not present in CreditPilot's demo dataset. Never paste vague or inaccurate reasons onto a customer notice.

**Related questions:** What is an adverse action notice? What are the limits of CreditPilot's score?
**Sources:** https://files.consumerfinance.gov/f/documents/cfpb_adverse_action_notice_circular_2023-09.pdf ; CreditPilot app (code)
