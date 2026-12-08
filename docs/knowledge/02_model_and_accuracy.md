# Model and accuracy

## Which model is used?
The main model is XGBoost with 13 numeric and 3 category features, 8 monotonic constraints, 600 trees, depth 5, learning rate 0.03 and sigmoid (Platt) calibration. Logistic Regression and a Decision Tree are kept for comparison.

## How accurate is it?
On the test set of 52,599 loans XGBoost has AUC 0.6645, PR-AUC 0.2196 and Brier 0.1101. Logistic Regression AUC is 0.6512 and Decision Tree AUC is 0.6275. At the 15% approve limit accuracy is 0.670, precision 0.208, recall 0.534 and F1 0.299. The riskiest 10% of borrowers contain 20% of all defaulters, about twice random.

## Why is AUC only about 0.66?
The data has accepted loans only, the FICO range is narrow (662-847), and int_rate, grade, installment and payment columns are excluded on purpose. Those are the lender's own verdict or come after the loan starts (leakage), so using them would give a fake high score.

## What does AUC mean?
The model ranks a random defaulter above a random non-defaulter about 66% of the time. 50% is guessing, 100% is perfect.

## Why is accuracy misleading here?
Only 13.2% of loans default, so a model that says "nobody defaults" scores 0.868 accuracy. That is why precision, recall, F1 and AUC are reported too.

## What are monotonic constraints?
Rules that keep the model sensible. Predicted risk can never fall when card use, DTI, loan amount, late payments, enquiries or public records go up, and never rises when FICO or income go up.

## Why sigmoid calibration?
Isotonic calibration was flat at the top, so every high-risk borrower read the same 42.3%. Sigmoid calibration has no flat parts, so a riskier borrower always reads riskier.

## Can I trust very high risks?
Risk above about 56% is outside the highest value in the test data (55.9%). Treat it as an extrapolation, not a measured figure.
