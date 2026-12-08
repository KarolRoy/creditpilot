# Score and bands

## What is the CreditPilot score, and what does a score of 600 mean?
The CreditPilot score runs from 300 to 900. It is built from the model's predicted default risk. An average-risk borrower (13.2% predicted default) is set to 600, so a score of 600 means average risk. Every 80 points (PDO = points to double the odds) the odds of default halve when the score goes up, and double when it goes down.

## Score bands
Bands from the refit on the Lending Club test set (actual / predicted default rate): Excellent 2.3% / 2.9%, Very good 4.4% / 5.1%, Good 7.7% / 7.6%, Fair 11.0% / 11.1%, Poor 16.4% / 15.9%, Very poor 23.8% / 24.3%. Predicted and actual rates are close, so the bands are well calibrated, and a worse band always means a higher default rate.

## Is the score the same as a FICO score?
No. The CreditPilot score is an educational score trained on Lending Club loans. It is not a FICO or bureau score and no lender uses it for real decisions.
