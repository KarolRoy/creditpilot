# The only place that lists modules. Adding a feature = add one file + one line here.
from src.modules import (
    borrower_score, borrower_why, borrower_improve, borrower_scam,
    lender_home, lender_review, lender_batch, lender_flags, lender_grades,
    lender_insights,
)

# Borrower tabs: Score, Why this score, Improve (with goal mode), Scam checker.
# History is not listed here: app.py opens it from the top-right Menu.
BORROWER_MODULES = [borrower_score, borrower_why, borrower_improve, borrower_scam]

# Menu order for Lender mode. The cut-off, bands and overview pages are not
# listed here: they appear as tabs inside lender_insights.
LENDER_MODULES = [
    lender_home,      # Applications
    lender_review,    # Applicant review
    lender_batch,     # Batch upload
    lender_flags,     # Red flags
    lender_grades,    # Risk grades
    lender_insights,  # Portfolio insights
]

# Old name kept so nothing else breaks.
MODULES = BORROWER_MODULES