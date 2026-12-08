from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from src.lc_flags import NUM, check, make_matrix, rule_table

NAME = "Red flags"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")
FLAG_FILE = Path("models/lc_flags.joblib")

STATUSES = ["New", "Under review", "Reviewed"]

# Fields copied to the Applicant review form when a flagged case is opened.
FORM_FIELDS = [
    "loan_amnt", "annual_inc", "dti", "revol_util", "open_acc",
    "fico", "delinq_2yrs", "emp_years", "purpose", "home_ownership",
]

COLUMN_NAMES = {
    "loan_amnt": "Loan amount ($)", "annual_inc": "Income ($)",
    "dti": "Debt-to-income", "revol_util": "Card use (%)",
    "open_acc": "Open accounts", "fico": "FICO",
    "delinq_2yrs": "Late payments", "emp_years": "Years employed",
    "reason": "Why flagged",
}

@st.cache_resource
def load_bundle():
    return joblib.load(FLAG_FILE)

@st.cache_data
def portfolio_view():
    bundle = load_bundle()
    df = pd.read_csv(TEST_FILE)
    clean = df.copy()
    for c in NUM:
        clean[c] = pd.to_numeric(clean[c], errors="coerce")
    score = -bundle["model"].score_samples(make_matrix(clean))
    flagged = (score >= bundle["threshold"]) | rule_table(clean).any(axis=1).values
    top = df.assign(_s=score)[flagged].sort_values("_s", ascending=False).head(15)
    res = check(top.drop(columns="_s"), bundle)
    table = top[NUM].copy()
    table["reason"] = res["reason"].values
    return {
        "checked": int(len(df)), "flagged": int(flagged.sum()), "top": table,
        "full": top.drop(columns="_s"),      # all columns, same index (the applicant number)
    }

def run(profile, ctx):
    needed = [FLAG_FILE, TEST_FILE]
    return {"missing": [str(p) for p in needed if not p.exists()]}

def render(result):
    st.subheader("Red flags")
    if result["missing"]:
        st.error("The red-flag check is not available right now.")
        return

    st.write(
        "Spots applications that look unusual, so a person can take a second look "
        "before deciding. A flag means **refer for review**. It is not a "
        "judgement that anything is wrong."
    )

    bundle = load_bundle()

    st.markdown("#### Check one application")
    a1, a2, a3, a4 = st.columns(4)
    loan = a1.number_input("Loan amount ($)", 0, 1000000, 15000, step=500, key="rf_loan")
    inc = a2.number_input("Yearly income ($)", 0, 50000000, 60000, step=1000, key="rf_inc")
    dti = a3.number_input("Debt-to-income", 0.0, 200.0, 18.0, step=1.0, key="rf_dti")
    util = a4.number_input("Card use (%)", 0.0, 300.0, 50.0, step=1.0, key="rf_util")
    b1, b2, b3, b4 = st.columns(4)
    acc = b1.number_input("Open accounts", 0, 100, 10, step=1, key="rf_acc")
    fico = b2.number_input("FICO score", 300, 850, 700, step=5, key="rf_fico")
    late = b3.number_input("Late payments (2 yrs)", 0, 50, 0, step=1, key="rf_late")
    emp = b4.number_input("Years employed", 0, 10, 5, step=1, key="rf_emp")

    if st.button("Check application", key="rf_go"):
        if loan <= 0 or inc <= 0:
            st.error("Loan amount and yearly income must both be above 0.")
        else:
            row = pd.DataFrame([{
                "loan_amnt": loan, "annual_inc": inc, "dti": dti, "revol_util": util,
                "open_acc": acc, "fico": fico, "delinq_2yrs": late, "emp_years": emp,
            }])
            res = check(row, bundle).iloc[0]
            if res["flagged"]:
                st.warning("Refer for review")
                for r in str(res["reason"]).split("; "):
                    if r:
                        st.write("- " + r)
            else:
                st.success("No red flags found.")

    st.markdown("#### Past loan file")
    st.markdown(
        '<span class="cp-tag">Demo data</span> Historical Lending Club test records, not live applications.',
        unsafe_allow_html=True,
    )
    try:
        view = portfolio_view()
    except Exception:
        st.error("The past loan file could not be checked.")
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("Applications checked", f"{view['checked']:,}")
    m2.metric("Referred for review", f"{view['flagged']:,}")
    m3.metric("Share referred", f"{view['flagged'] / view['checked'] * 100:.1f}%")

    # ---------- review queue: status and a note for each flagged case ----------
    top = view["top"]
    reviews = st.session_state.setdefault("rf_reviews", {})
    labels = [f"Applicant #{i}" for i in top.index]
    status = [reviews.get(lab, {}).get("status", "New") for lab in labels]
    counts = {"All": len(labels), **{x: status.count(x) for x in STATUSES}}

    st.markdown("**Review queue: the 15 most unusual applications**")
    chosen = st.radio("Show", ["All"] + STATUSES, horizontal=True, key="rf_filter",
                      format_func=lambda o: f"{o} ({counts[o]})")
    keep = [i for i, st_ in enumerate(status) if chosen == "All" or st_ == chosen]
    if not keep:
        st.info("No flagged applications have this status.")
        return

    t = top.iloc[keep].rename(columns=COLUMN_NAMES)
    t.insert(0, "Applicant", [labels[i] for i in keep])
    t["Review status"] = [status[i] for i in keep]
    t["Note"] = [reviews.get(labels[i], {}).get("note", "") for i in keep]
    event = st.dataframe(
        t, width="stretch", hide_index=True, on_select="rerun",
        selection_mode="single-row", key=f"rf_queue_{chosen}",
    )
    st.caption("Click a row to read the reason, set its status and write a review note. Notes are kept for this session.")

    rows = event.selection.rows
    if rows:
        pos = keep[rows[0]]
        label = labels[pos]
        idx = top.index[pos]
        with st.container(border=True):
            st.markdown(f"**{label}**")
            reasons = [r for r in str(top["reason"].iloc[pos]).split("; ") if r]
            st.write("Why it was flagged:")
            for r in reasons:
                st.write("- " + r)
            saved = reviews.get(label, {})
            new_status = st.selectbox(
                "Review status", STATUSES, index=STATUSES.index(saved.get("status", "New")),
                key=f"rf_status_{label}",
            )
            note = st.text_area("Review note", value=saved.get("note", ""), key=f"rf_note_{label}",
                                placeholder="What did you check, and what did you decide?")
            b1, b2, _gap = st.columns([1, 1.4, 4])
            if b1.button("Save review", key=f"rf_save_{label}"):
                reviews[label] = {"status": new_status, "note": note.strip()}
                st.rerun()
            if b2.button("Open applicant", key=f"rf_open_{label}"):
                full = view["full"].loc[idx]
                pf = {k: full[k] for k in FORM_FIELDS if k in view["full"].columns}
                pf["label"] = label
                st.session_state["lc_prefill"] = pf
                st.session_state["_goto"] = "Applicant review"
                st.rerun()

    st.caption(
        "A flag means a person should take a second look. It is a rule or an unusual-pattern signal, "
        "never proof of fraud. Unusual does not mean risky: plenty of flagged applicants are high earners "
        "who repay on time, so use this alongside the default risk, not instead of it."
    )