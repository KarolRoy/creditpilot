---
title: Troubleshooting CreditPilot (Borrower Guide)
roles: [borrower, admin]
category: troubleshooting
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Troubleshooting CreditPilot (Borrower Guide)

## Why do Score, Why this score, and Improve say "No assessment yet"?
Those tabs only display results after you complete the 3-step assessment on the **Home** page and click **Check my score** on the Review screen. If you click directly onto **Score**, **Why this score**, or **Improve** first, or if your browser refreshed and cleared session memory, the app shows an info message with a **Start credit assessment** button to take you back to Step 1.

## Why did the form give me a red error under FICO score, income, or loan amount?
CreditPilot validates inputs before moving to the next step. **Yearly income ($)** and **Loan amount ($)** must both be strictly above `$0`. For **FICO score**, you must enter either `0` (if you do not know your FICO score) or a number between `660` and `850`. Any number from `1` to `659` or above `850` triggers a validation error because the app's historical US loan data only covered FICO scores of 660 and above.

## Why did my past assessment disappear from History?
CreditPilot saves up to 10 assessments strictly in your active browser session (`st.session_state`), with no database behind it. Reloading the browser page, closing the tab, or restarting the Streamlit server clears `bf_history` completely. Also, running the exact same profile twice in a row does not add a duplicate entry. Always click **Download report** on the **Score** or **History** page if you want a permanent copy.

## Why does the Improve page say "None of these can go lower" or show 0 points gained?
The **Improve** page only steps down three inputs toward fixed floors: card use down to 5 percent, DTI down to 3 percent, and loan amount down to $1,000. If your entered profile is already at or below all three floors, there are no lower steps left to test. If moving one slider shows `+0` points, that small change did not cross a rounded score point—try combining larger steps across two sliders.

## Why does Why this score say "Nothing in your details pushes your risk up noticeably"?
The **Why this score** page hides very tiny factor effects (below a 0.005 log-odds shift) so the screen stays focused on what actually matters. If your entered profile has low risk across almost every field—such as high income, low DTI, zero late payments, and low card use—no single input may push risk up enough to appear in the "raised risk" list, which is completely normal.

## Why did Ask CreditPilot say it cannot answer my question or only show a fallback?
Ask CreditPilot only answers questions covered in CreditPilot's educational knowledge base for your current role. If you ask about unrelated topics (like sports, coding, or personal tax advice) or ask for technical model internals while in Borrower mode, the chatbot returns a polite fallback message instead of guessing. Try rephrasing your question around FICO scores, CreditPilot pages, credit reports, or scams.

**Related questions:** How do I use Ask CreditPilot? How do I use the Home and History pages?
**Sources:** CreditPilot app (code)
