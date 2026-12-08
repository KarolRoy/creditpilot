---
title: Data and Privacy FAQ
roles: [borrower, lender, admin]
category: faq
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Data and Privacy FAQ

## Does CreditPilot save my personal details or assessment answers?
No. CreditPilot does not have a database or user accounts, and it does not permanently store anything you type. Your Borrower assessment answers (`borrower_profile`), latest summary, and up to 10 recent assessments (`bf_history`) live only in Streamlit's temporary `st.session_state` in memory while your browser session is open. Once you close the browser tab or restart the app, all entered profiles and history are cleared.

## Does the Scam checker save the messages I paste into it?
No. The Scam checker runs locally inside your current session using pattern matching and rule checks. Nothing you paste into the text box, tick in the checkboxes, or type into the upfront fee and APR boxes is saved to disk or sent to an external database. Refreshing or closing the session clears those inputs.

## Does CreditPilot pull my real credit report or ask for my Social Security number?
No. CreditPilot never connects to Equifax, Experian, TransUnion, or CIBIL, and it never asks for your name, address, phone number, bank login, card number, or government ID such as a Social Security number or Aadhaar. You only enter summary financial numbers (like yearly income, card use percentage, and loan amount) or optionally an approximate FICO score.

## What happens to CSV files uploaded in Lender Batch upload?
CSV files uploaded on the Lender Batch upload page are read into memory during your active Streamlit session to validate rows, compute default risks and expected losses, and let you download the scored CSV. They are stored in session memory only (`lc_batch_result`) for display and export, not written into a permanent database on disk. Remember to avoid uploading real personally identifiable customer data (names, SSNs) in demo tools.

## What happens to my questions in Ask CreditPilot?
Your chat conversation is stored only in your current browser session (`st.session_state`) so the assistant can follow up on your earlier question. When you ask a question that passes the relevance check and a Gemini API key is configured, the app sends your question, the last few chat turns, and the matched educational passages from the Learn folder to Google's Gemini API to generate a plain-language reply. Do not type private account numbers or personal IDs into the chat box.

## Does CreditPilot require a login or password?
No. Currently CreditPilot does not use user accounts, login forms, or passwords. You switch between views directly from the top bar selector (`Borrower`, `Lender`, or `Admin`). Because there is no server-side profile storage, downloading your `.txt` report on the Score or History page is the only way to keep a copy of a Borrower assessment after you leave.

**Related questions:** How do I download my assessment report? What is CreditPilot?
**Sources:** CreditPilot app (code)
