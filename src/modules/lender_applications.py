import math
from pathlib import Path

import pandas as pd
import streamlit as st

NAME = "Applications"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")
QUEUE_SIZE = 100
ATTENTION_SIZE = 5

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

FILTERS = ["All", "Pending", "High risk", "Sent to review", "Approved", "Declined"]
SORTS = ["Highest risk first", "Lowest risk first", "Largest loan first", "Applicant number"]
PAGE_SIZES = [10, 25, 50]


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


def open_applicant(df, labels, pos):
    """Copy one applicant into the review form and go to the Applicant review page."""
    row = df.iloc[pos]
    pf = {k: row[k] for k in FORM_FIELDS if k in df.columns}
    pf["label"] = labels[pos]
    st.session_state["lc_prefill"] = pf
    st.session_state["_goto"] = "Applicant review"
    st.rerun()


def set_filter(name):
    st.session_state["app_filter"] = name


def clear_filters():
    st.session_state["app_filter"] = "All"
    st.session_state["app_search"] = ""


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
    risk_pct = (df["pd_cal"] * 100).values
    badges = [risk_badge(p, approve_pct, decline_pct) for p in df["pd_cal"]]
    suggested = [suggest(p, approve_pct, decline_pct) for p in df["pd_cal"]]
    status = [STATUS[s["decision"]] if s else "Pending" for s in saved]

    # ---------- work overview: every number opens the matching list ----------
    n_pending = status.count("Pending")
    n_high = sum(1 for b in badges if b.endswith("High"))
    n_done = len(status) - n_pending
    counts = {
        "All": len(status),
        "Pending": n_pending,
        "High risk": n_high,
        "Sent to review": status.count("Sent to review"),
        "Approved": status.count("Approved"),
        "Declined": status.count("Declined"),
    }

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Awaiting review", f"{n_pending:,}")
    c1.button("Show pending", key="ov_pending", on_click=set_filter, args=("Pending",))
    c2.metric("High-risk cases", f"{n_high:,}")
    c2.button("Show high risk", key="ov_high", on_click=set_filter, args=("High risk",))
    c3.metric("Decided so far", f"{n_done:,}")
    c3.button("Show approved", key="ov_done", on_click=set_filter, args=("Approved",))
    c4.metric("Average predicted risk", f"{risk_pct.mean():.1f}%")

    # ---------- needs attention: highest-risk applications still waiting ----------
    waiting = sorted((i for i, s in enumerate(status) if s == "Pending"), key=lambda i: -risk_pct[i])
    st.markdown("#### Needs attention")
    if not waiting:
        st.success("Nothing is waiting. Every application in this list has a decision.")
    else:
        st.caption("Highest predicted risk first, among applications with no decision yet.")
        for i in waiting[:ATTENTION_SIZE]:
            a, b, c, d, e = st.columns([2, 1.3, 1.3, 1.6, 1.2], vertical_alignment="center")
            a.markdown(f"**{labels[i]}**")
            b.write(f"${df['loan_amnt'].iloc[i]:,.0f}")
            c.write(f"{risk_pct[i]:.1f}% - {badges[i]}")
            d.write(f"Suggested: {suggested[i]}")
            if e.button("Review", key=f"attn_{i}"):
                open_applicant(df, labels, i)

    # ---------- find and filter ----------
    st.markdown("#### All applications")
    f1, f2, f3 = st.columns([3, 2, 1.4])
    f1.text_input("Search by applicant number", key="app_search", placeholder="For example 1042")
    sort_by = f2.selectbox("Sort by", SORTS, key="app_sort")
    page_size = f3.selectbox("Rows per page", PAGE_SIZES, key="app_page_size")
    chosen = st.radio(
        "Show", FILTERS, horizontal=True, key="app_filter",
        format_func=lambda o: f"{o} ({counts[o]})",
    )

    q = st.session_state.get("app_search", "").strip().lower().replace("#", "").replace("applicant", "").strip()
    keep = []
    for i in range(len(df)):
        if chosen == "Pending" and status[i] != "Pending":
            continue
        if chosen == "High risk" and not badges[i].endswith("High"):
            continue
        if chosen in ("Sent to review", "Approved", "Declined") and status[i] != chosen:
            continue
        if q and q not in labels[i].lower().replace("applicant #", ""):
            continue
        keep.append(i)

    if sort_by == "Highest risk first":
        keep.sort(key=lambda i: -risk_pct[i])
    elif sort_by == "Lowest risk first":
        keep.sort(key=lambda i: risk_pct[i])
    elif sort_by == "Largest loan first":
        keep.sort(key=lambda i: -df["loan_amnt"].iloc[i])

    if not keep:
        st.info("No applications match these filters.")
        st.button("Clear filters", key="app_clear", on_click=clear_filters)
        st.caption("About this data: demo records, Lending Club loans (US, USD, 2013-2014). Estimates only.")
        return

    n_pages = max(1, math.ceil(len(keep) / page_size))
    page_no = 1
    if n_pages > 1:
        page_no = st.selectbox("Page", list(range(1, n_pages + 1)), key=f"app_page_{n_pages}_{page_size}")
    start = (page_no - 1) * page_size
    shown = keep[start:start + page_size]
    st.caption(
        f"Showing {start + 1}-{start + len(shown)} of {len(keep)}. "
        "Click a row to open that applicant. "
        f"Suggestions use your approval rules (approve up to {approve_pct:g}%, "
        f"decline above {decline_pct:g}%)."
    )

    view = pd.DataFrame({
        "Applicant": [labels[i] for i in shown],
        "Loan amount": df["loan_amnt"].round(0).astype(int).values[shown],
        "Predicted risk": risk_pct.round(1)[shown],
        "Risk level": [badges[i] for i in shown],
        "Suggested decision": [suggested[i] for i in shown],
        "Application status": [status[i] for i in shown],
    })
    if "purpose" in df.columns:
        view.insert(
            2, "Purpose",
            df["purpose"].astype(str).str.replace("_", " ").str.capitalize().values[shown],
        )
    if "annual_inc" in df.columns:
        view.insert(2, "Income", df["annual_inc"].round(0).astype(int).values[shown])

    # The key changes with the list, so an old row selection can never open the wrong applicant.
    sig = abs(hash((chosen, q, sort_by, page_size, page_no, tuple(shown))))
    event = st.dataframe(
        view,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=f"lc_queue_{sig}",
        width="stretch",
        height=min(460, 38 + 35 * len(view)),
        column_config={
            "Loan amount": st.column_config.NumberColumn(format="$%d"),
            "Income": st.column_config.NumberColumn(format="$%d"),
            "Predicted risk": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )

    rows = event.selection.rows
    if rows:
        open_applicant(df, labels, shown[rows[0]])

    st.caption(
        "Predicted risk is the model's estimate. Suggested decision is the model's rule. "
        "Application status is what a person has actually decided. "
        "About this data: demo records, Lending Club loans (US, USD, 2013-2014). Estimates only."
    )