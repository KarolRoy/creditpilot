from pathlib import Path

import pandas as pd
import streamlit as st

NAME = "Applications"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")
QUEUE_SIZE = 100

# Fields copied to the Applicant review form when a row is opened.
FORM_FIELDS = [
    "loan_amnt", "annual_inc", "dti", "revol_util", "open_acc",
    "fico", "delinq_2yrs", "emp_years", "purpose", "home_ownership",
]

STATUS = {
    "Approve": "Approved",
    "Review": "Sent to review",
    "Decline": "Declined",
}


@st.cache_data
def load_queue():
    df = pd.read_csv(TEST_FILE)
    n = min(QUEUE_SIZE, len(df))
    return df.sample(n=n, random_state=7).sort_index()


def suggest(pd_cal, approve_pct, decline_pct):
    risk = pd_cal * 100
    if risk <= approve_pct:
        return "Approve"
    if risk > decline_pct:
        return "Decline"
    return "Review"


def risk_badge(pd_cal, approve_pct, decline_pct):
    risk = pd_cal * 100
    if risk <= approve_pct:
        return "🟢 Low"
    if risk > decline_pct:
        return "🔴 High"
    return "🟡 Medium"


def run(profile, ctx):
    if not TEST_FILE.exists():
        return {"ok": False}
    df = load_queue()
    if "pd_cal" not in df.columns or "loan_amnt" not in df.columns:
        return {"ok": False}
    return {"ok": True, "df": df}


def render(result):
    st.subheader("Applications")
    if not result["ok"]:
        st.error("Applications are not available right now.")
        return

    df = result["df"]
    approve_pct = float(st.session_state.get("lcr_approve", 15.0))
    decline_pct = float(st.session_state.get("lcr_decline", 25.0))
    decisions = st.session_state.get("lc_decisions", {})

    labels = [f"Applicant #{i}" for i in df.index]
    saved = [decisions.get(lab) for lab in labels]
    pending = sum(1 for s in saved if s is None)
    approved = sum(1 for s in saved if s and s["decision"] == "Approve")

    c1, c2, c3 = st.columns(3)
    c1.metric("Pending", f"{pending:,}")
    c2.metric("Approved", f"{approved:,}")
    c3.metric("Average risk", f"{df['pd_cal'].mean() * 100:.1f}%")

    st.caption(
        "Click a row to open that applicant. "
        f"Suggestions use your approval rules (approve up to {approve_pct:g}%, "
        f"decline above {decline_pct:g}%)."
    )

    view = pd.DataFrame({
        "Applicant": labels,
        "Loan amount": df["loan_amnt"].round(0).astype(int).values,
        "Default risk": (df["pd_cal"] * 100).round(1).values,
        "Risk": [risk_badge(p, approve_pct, decline_pct) for p in df["pd_cal"]],
        "Suggested": [suggest(p, approve_pct, decline_pct) for p in df["pd_cal"]],
        "Status": [STATUS[s["decision"]] if s else "Pending" for s in saved],
    })
    if "purpose" in df.columns:
        view.insert(
            2, "Purpose",
            df["purpose"].astype(str).str.replace("_", " ").str.capitalize().values,
        )
    if "annual_inc" in df.columns:
        view.insert(2, "Income", df["annual_inc"].round(0).astype(int).values)

    event = st.dataframe(
        view,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="lc_queue",
        width="stretch",
        height=460,
        column_config={
            "Loan amount": st.column_config.NumberColumn(format="$%d"),
            "Income": st.column_config.NumberColumn(format="$%d"),
            "Default risk": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )

    rows = event.selection.rows
    if rows:
        pos = rows[0]
        row = df.iloc[pos]
        pf = {k: row[k] for k in FORM_FIELDS if k in df.columns}
        pf["label"] = labels[pos]
        st.session_state["lc_prefill"] = pf
        st.session_state["_goto"] = "Applicant review"
        st.rerun()

    st.caption("About this data: Lending Club loans (US, USD, 2013-2014). Estimates only.")