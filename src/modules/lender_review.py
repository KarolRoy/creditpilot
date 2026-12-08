import html
import json
from datetime import datetime
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import xgboost as xgb

from frontend import style

NAME = "Applicant review"
ENABLED = True
TEST_FILE = Path("data/clean/lc_test.csv")
NICE = {
    "loan_amnt": "Loan amount",
    "annual_inc": "Annual income",
    "dti": "Debt-to-income",
    "revol_util": "Card use",
    "open_acc": "Open accounts",
    "fico": "FICO score",
    "delinq_2yrs": "Late payments (2 yrs)",
    "emp_years": "Years employed",
    "inq_last_6mths": "Credit enquiries (6 months)",
    "pub_rec": "Public records",
    "revol_bal": "Card balance",
    "total_acc": "Total credit accounts",
    "credit_hist_years": "Credit history (years)",
}
HOME_LABELS = {
    "MORTGAGE": "Mortgage",
    "OWN": "Own",
    "RENT": "Rent",
    "OTHER": "Other",
}
# Wording used for the suggestion (before a person decides).
SUGGEST = {
    "Approve": "Approve",
    "Review": "Send to review",
    "Decline": "Decline",
}
# Wording used for a saved decision (after a person decides).
STATUS = {
    "Approve": "Approved",
    "Review": "Sent to review",
    "Decline": "Declined",
}
# Session keys of the form widgets (so another page can pre-fill them).
K = {
    "loan": "lcr_loan",
    "inc": "lcr_inc",
    "dti": "lcr_dti",
    "util": "lcr_util",
    "fico": "lcr_fico",
    "open": "lcr_open",
    "delinq": "lcr_delinq",
    "emp": "lcr_emp",
    "purpose": "lcr_purpose",
    "home": "lcr_home",
    "approve": "lcr_approve",
    "decline": "lcr_decline",
    "inq": "lcr_inq",
    "pub": "lcr_pub",
    "rbal": "lcr_rbal",
    "tacc": "lcr_tacc",
    "hist": "lcr_hist",
    "verif": "lcr_verif",
}
# Optional extra numbers (only used when the trained model has them).
NEW_FIELDS = [
    ("inq_last_6mths", "inq"),
    ("pub_rec", "pub"),
    ("revol_bal", "rbal"),
    ("total_acc", "tacc"),
    ("credit_hist_years", "hist"),
]


@st.cache_resource
def load_assets():
    model = joblib.load("models/lc_model.joblib")
    cal = joblib.load("models/lc_model_calibrated.joblib")
    with open("models/lc_prep_params.json") as f:
        params = json.load(f)
    return model, cal, params


def calibrate(cal, raw):
    """Raw XGBoost risk -> default probability with the sigmoid (Platt) calibrator.
    Works for one number or a list/array. Same maths as src\\lc_engine.py."""
    p = np.clip(np.asarray(raw, dtype=float), 1e-6, 1 - 1e-6)
    x = np.log(p / (1 - p)).reshape(-1, 1)
    return cal.predict_proba(x)[:, 1]


@st.cache_data
def average_loss_fraction():
    """Average share of the loan lost when a loan defaults (from past loans)."""
    df = pd.read_csv(TEST_FILE, usecols=["default", "profit", "loan_amnt"])
    d = df[df["default"] == 1]
    return float((-d["profit"] / d["loan_amnt"]).mean())


def make_row(inp, params):
    """One person -> the exact columns the model expects.
    A missing number becomes the typical (median) value; a missing category
    becomes the most common value from training."""
    clean = dict(inp)
    for col in params["num"]:
        v = clean.get(col)
        if v is None or (isinstance(v, float) and np.isnan(v)):
            clean[col] = params["medians"][col]
    defaults = params.get("cat_defaults", {})
    for col in params["cat"]:
        v = clean.get(col)
        if v is None or (isinstance(v, float) and np.isnan(v)):
            clean[col] = defaults.get(col, "unknown")
    df = pd.DataFrame([clean])
    X = df[params["num"] + params["cat"]]
    X = pd.get_dummies(X, columns=params["cat"])
    X = X.reindex(columns=params["columns"], fill_value=0)
    return X.astype(float)


def readable(col, value):
    if col in NICE:
        return NICE[col], value
    if col.startswith("purpose_"):
        return "Purpose: " + col[len("purpose_"):].replace("_", " "), None
    if col.startswith("home_ownership_"):
        return "Home: " + col[len("home_ownership_"):].lower(), None
    if col.startswith("verification_status_"):
        return "Income: " + col[len("verification_status_"):].lower(), None
    return col, value


def purpose_label(p):
    return p.replace("_", " ").capitalize()


def home_label(h):
    return HOME_LABELS.get(h, h.capitalize())


def check_inputs(inp):
    problems = []
    if inp["loan_amnt"] <= 0:
        problems.append("Loan amount must be above 0.")
    if inp["annual_inc"] <= 0:
        problems.append("Annual income must be above 0.")
    if not 0 <= inp["dti"] <= 100:
        problems.append("Debt-to-income must be between 0 and 100.")
    if not 0 <= inp["revol_util"] <= 150:
        problems.append("Card use must be between 0 and 150.")
    return problems


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def apply_prefill(pf, purposes, homes, verifs):
    """Copy an applicant from the Applications queue into the form widgets."""
    s = st.session_state
    if "loan_amnt" in pf:
        s[K["loan"]] = max(1, int(round(pf["loan_amnt"])))
    if "annual_inc" in pf:
        s[K["inc"]] = max(1, int(round(pf["annual_inc"])))
    if "dti" in pf:
        s[K["dti"]] = float(clamp(pf["dti"], 0.0, 100.0))
    if "revol_util" in pf:
        s[K["util"]] = float(clamp(pf["revol_util"], 0.0, 150.0))
    if "fico" in pf:
        s[K["fico"]] = int(clamp(round(pf["fico"]), 300, 850))
    if "open_acc" in pf:
        s[K["open"]] = int(clamp(round(pf["open_acc"]), 0, 80))
    if "delinq_2yrs" in pf:
        s[K["delinq"]] = int(clamp(round(pf["delinq_2yrs"]), 0, 30))
    if "emp_years" in pf:
        s[K["emp"]] = int(clamp(round(pf["emp_years"]), 0, 10))
    if pf.get("purpose") in purposes:
        s[K["purpose"]] = pf["purpose"]
    if pf.get("home_ownership") in homes:
        s[K["home"]] = pf["home_ownership"]
    # Optional extras (only if the queue supplies them and the form has them)
    for col, k in NEW_FIELDS:
        if col in pf and K[k] in s and pf[col] is not None and not pd.isna(pf[col]):
            s[K[k]] = int(max(0, round(pf[col])))
    if pf.get("verification_status") in verifs and K["verif"] in s:
        s[K["verif"]] = pf["verification_status"]


def inputs_from_state(params):
    s = st.session_state
    inp = {
        "loan_amnt": float(s[K["loan"]]), "annual_inc": float(s[K["inc"]]),
        "dti": float(s[K["dti"]]), "revol_util": float(s[K["util"]]),
        "open_acc": float(s[K["open"]]), "fico": float(s[K["fico"]]),
        "delinq_2yrs": float(s[K["delinq"]]), "emp_years": float(s[K["emp"]]),
        "purpose": s[K["purpose"]], "home_ownership": s[K["home"]],
    }
    for col, k in NEW_FIELDS:
        if col in params["num"] and K[k] in s:
            inp[col] = float(s[K[k]])
    if "verification_status" in params["cat"] and K["verif"] in s:
        inp["verification_status"] = s[K["verif"]]
    return inp


def compute(inp, approve_below, decline_above, model, cal, params, label=None):
    X = make_row(inp, params)
    raw = float(model.predict_proba(X)[:, 1][0])
    pd_cal = float(calibrate(cal, [raw])[0])
    contrib = model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[0][:-1]
    lgd = average_loss_fraction()
    return {
        "inp": inp, "X": X, "pd": pd_cal, "lgd": lgd,
        "loss": pd_cal * inp["loan_amnt"] * lgd,
        "contrib": list(contrib),
        "approve_below": approve_below / 100.0,
        "decline_above": decline_above / 100.0,
        "label": label,
    }


def risk_band(pd_cal, r):
    """Low / Medium / High from the lender's own approve and decline levels."""
    if pd_cal <= r["approve_below"]:
        return "Low", "good"
    if pd_cal > r["decline_above"]:
        return "High", "bad"
    return "Medium", "warn"


def chip(text, cls=""):
    return f'<span class="cp-chip {cls}"><i></i>{html.escape(text)}</span>'


def decision_box(r, decision, rows):
    """Final decision: pick an option, confirm it, and a note is required."""
    key = r.get("label") or "Manual entry"
    who = r.get("label") or "this application"
    factors = "; ".join(
        f"{lab} {'raised' if c > 0 else 'lowered'} the risk" for lab, c in rows[:3]
    )
    default_note = (
        f"Suggested: {SUGGEST[decision].lower()}. "
        f"Default risk {r['pd'] * 100:.1f}%, expected loss ${r['loss']:,.0f}. "
        f"Main factors: {factors}."
    )
    st.markdown("#### Your decision")
    st.caption(
        "The model only gives a suggestion (highlighted). You make the final call: "
        "choose an option, then confirm it. A note is required."
    )
    note = st.text_area(
        "Decision note (required, you can edit it)",
        value=default_note,
        key=f"lcr_note_{key}_{r['pd'] * 1000:.0f}",
    )
    b1, b2, b3 = st.columns(3)
    picked = None
    if b1.button("Approve", key="lcr_btn_approve",
                 type="primary" if decision == "Approve" else "secondary",
                 use_container_width=True):
        picked = "Approve"
    if b2.button("Send to review", key="lcr_btn_review",
                 type="primary" if decision == "Review" else "secondary",
                 use_container_width=True):
        picked = "Review"
    if b3.button("Decline", key="lcr_btn_decline",
                 type="primary" if decision == "Decline" else "secondary",
                 use_container_width=True):
        picked = "Decline"
    if picked:
        st.session_state["lcr_pending"] = {"key": key, "choice": picked}
    pend = st.session_state.get("lcr_pending")
    if pend and pend["key"] == key:
        st.warning(
            f"Please confirm: mark {who} as **{STATUS[pend['choice']]}**? "
            f"The model suggested: {SUGGEST[decision]}."
        )
        c1, c2, _gap = st.columns([1.2, 1, 3])
        if c1.button("Confirm decision", key="lcr_confirm", type="primary"):
            if not note.strip():
                st.error("Please add a note before confirming.")
            else:
                stamp = datetime.now().strftime("%d %b %Y, %H:%M")
                st.session_state.setdefault("lc_decisions", {})[key] = {
                    "decision": pend["choice"],
                    "note": note.strip(),
                    "time": stamp,
                }
                st.session_state.setdefault("lc_history", {}).setdefault(key, []).append(
                    {"time": stamp, "decision": pend["choice"], "note": note.strip()}
                )
                st.session_state.pop("lcr_pending", None)
                st.rerun()
        if c2.button("Cancel", key="lcr_cancel"):
            st.session_state.pop("lcr_pending", None)
            st.rerun()
    saved = st.session_state.get("lc_decisions", {}).get(key)
    if saved:
        st.success(
            f"Saved: {who} - {STATUS[saved['decision']]}. "
            "Open Applications to see the queue update."
        )
    history = st.session_state.get("lc_history", {}).get(key, [])
    if history:
        st.markdown("#### Decision history")
        st.caption("Recorded in this session only.")
        for h in reversed(history):
            st.write(f"- **{h['time']}** - {STATUS[h['decision']]}. {h['note']}")


def run(profile, ctx):
    needed = ["models/lc_model.joblib", "models/lc_model_calibrated.joblib",
              "models/lc_prep_params.json", "data/clean/lc_test.csv"]
    missing = [p for p in needed if not Path(p).exists()]
    return {"missing": missing}


def show_result(r, params):
    """The applicant detail workspace: summary, risk, reasons, decision."""
    pd_cal = r["pd"]
    if pd_cal <= r["approve_below"]:
        decision = "Approve"
    elif pd_cal > r["decline_above"]:
        decision = "Decline"
    else:
        decision = "Review"
    band, band_cls = risk_band(pd_cal, r)
    key = r.get("label") or "Manual entry"
    saved = st.session_state.get("lc_decisions", {}).get(key)
    status = STATUS[saved["decision"]] if saved else "Awaiting decision"
    inp = r["inp"]

    # header: who + three separate labels (risk / suggestion / status)
    st.markdown(f"### {html.escape(key)}")
    source = chip("Demo data", "") if r.get("label") else chip("Manually entered", "")
    st.markdown(
        source + " "
        + chip(f"Predicted risk: {band}", band_cls) + " "
        + chip(f"Suggested decision: {SUGGEST[decision]}", band_cls) + " "
        + chip(f"Application status: {status}", "good" if saved else ""),
        unsafe_allow_html=True,
    )

    # applicant summary
    with style.card("lcr_summary"):
        style.card_title("Applicant summary", "What was entered for this assessment")
        s1, s2, s3, s4 = st.columns(4)
        with s1:
            style.stat("Requested loan", f"${inp['loan_amnt']:,.0f}")
        with s2:
            style.stat("Annual income", f"${inp['annual_inc']:,.0f}")
        with s3:
            style.stat("Loan purpose", purpose_label(inp["purpose"]))
        with s4:
            style.stat("Assessed on", datetime.now().strftime("%d %b %Y"))

    # risk assessment
    st.markdown("#### Risk assessment")
    m1, m2, m3 = st.columns(3)
    m1.metric("Default risk", f"{pd_cal * 100:.1f}%")
    m2.metric("Expected loss", f"${r['loss']:,.0f}")
    m3.metric("Suggestion", SUGGEST[decision])
    if decision == "Approve":
        st.success("Default risk is within your approve level.")
    elif decision == "Review":
        st.warning("Default risk is in the middle zone. A person should look at this one.")
    else:
        st.error("Default risk is above your decline level. A person should confirm.")
    st.caption(
        "Expected loss = default risk x loan amount x the share of a loan "
        f"usually lost when a borrower defaults (about {r['lgd'] * 100:.0f}% on past loans). "
        "Risk level and suggestion come from your approve and decline levels, not from the model alone."
    )

    # reasons
    prefixes = tuple(c + "_" for c in params["cat"])
    X = r["X"]
    rows = []
    for col, val, c in zip(X.columns, X.iloc[0].tolist(), r["contrib"]):
        is_dummy = col.startswith(prefixes)
        if is_dummy and val == 0:
            continue
        lab, shown = readable(col, val)
        if shown is not None:
            lab = f"{lab} ({shown:,.0f})" if abs(shown) >= 100 else f"{lab} ({shown:g})"
        rows.append((lab, float(c)))
    rows.sort(key=lambda t: abs(t[1]), reverse=True)
    st.markdown("#### Why the model predicted this")
    up = [(lab, c) for lab, c in rows if c > 0][:3]
    down = [(lab, c) for lab, c in rows if c < 0][:3]
    w1, w2 = st.columns(2)
    with w1:
        st.markdown("**Pushed the risk up**")
        if up:
            for lab, _c in up:
                st.write(f"- {lab}")
        else:
            st.caption("Nothing pushed the risk up noticeably.")
    with w2:
        st.markdown("**Pushed the risk down**")
        if down:
            for lab, _c in down:
                st.write(f"- {lab}")
        else:
            st.caption("Nothing pushed the risk down noticeably.")
    top = rows[:8][::-1]
    fig = go.Figure(go.Bar(
        x=[c for _, c in top], y=[l for l, _ in top], orientation="h",
        marker_color=["#d9534f" if c > 0 else "#2ca25f" for _, c in top],
    ))
    fig.update_layout(
        xaxis_title="Lowers risk  <  0  >  Raises risk",
        margin=dict(t=10), height=350,
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Red bars push the risk up, green bars push it down. This shows how the model used "
        "each input for this prediction. It does not prove what caused the outcome. "
        "Your approve and decline levels are a policy choice, not a model output."
    )

    decision_box(r, decision, rows)


def render(result):
    st.subheader("Applicant review")
    if result["missing"]:
        st.error("Applicant review is not available right now.")
        return
    model, cal, params = load_assets()
    purposes = sorted(c[len("purpose_"):] for c in params["columns"] if c.startswith("purpose_"))
    all_homes = sorted(c[len("home_ownership_"):] for c in params["columns"] if c.startswith("home_ownership_"))
    homes = [h for h in all_homes if h not in ("ANY", "NONE")] or all_homes
    verifs = sorted(c[len("verification_status_"):] for c in params["columns"]
                    if c.startswith("verification_status_"))
    med = params["medians"]
    show_new = [(col, k) for col, k in NEW_FIELDS if col in params["num"]]
    show_verif = "verification_status" in params["cat"] and bool(verifs)
    # Starting values (used only when the widget has no value yet).
    defaults = {
        K["loan"]: 12000, K["inc"]: 60000, K["dti"]: 18.0, K["util"]: 50.0,
        K["fico"]: 690, K["open"]: int(round(med.get("open_acc", 10))),
        K["delinq"]: 0, K["emp"]: 5,
        K["purpose"]: "debt_consolidation" if "debt_consolidation" in purposes else purposes[0],
        K["home"]: homes[0],
        K["approve"]: 15.0, K["decline"]: 25.0,
    }
    for col, k in show_new:
        defaults[K[k]] = int(round(med.get(col, 0)))
    if show_verif:
        vd = params.get("cat_defaults", {}).get("verification_status")
        defaults[K["verif"]] = vd if vd in verifs else verifs[0]
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
    # Applicant sent from the Applications queue: fill the form and review now.
    pf = st.session_state.pop("lc_prefill", None)
    if pf:
        apply_prefill(pf, purposes, homes, verifs)
        inp = inputs_from_state(params)
        problems = check_inputs(inp)
        if problems:
            st.session_state.pop("lc_review", None)
            for p in problems:
                st.error(p)
        else:
            st.session_state["lc_review"] = compute(
                inp, st.session_state[K["approve"]], st.session_state[K["decline"]],
                model, cal, params, label=pf.get("label"),
            )
        st.session_state.pop("lcr_pending", None)

    # The result is drawn ABOVE the form, so it is the first thing a lender sees.
    result_box = st.container()

    has_result = bool(st.session_state.get("lc_review"))
    with st.expander("Applicant details and approval rules", expanded=not has_result):
        st.write(
            "Check the details below, then press Review application. "
            "You will see the default risk, the expected loss and the main reasons."
        )
        with st.form("lc_review_form"):
            c1, c2 = st.columns(2)
            with c1:
                st.number_input("Loan amount ($)", min_value=0, step=500, key=K["loan"])
                st.number_input("Annual income ($)", min_value=0, step=1000, key=K["inc"])
                st.number_input("Debt-to-income (%)", min_value=0.0, max_value=100.0, step=1.0, format="%.1f", key=K["dti"])
                st.number_input("Card use (%)", min_value=0.0, max_value=150.0, step=1.0, format="%.1f", key=K["util"])
                st.selectbox("Loan purpose", purposes, format_func=purpose_label, key=K["purpose"])
            with c2:
                st.number_input("FICO score", min_value=300, max_value=850, step=1, key=K["fico"])
                st.number_input("Open credit accounts", min_value=0, max_value=80, step=1, key=K["open"])
                st.number_input("Late payments in last 2 years", min_value=0, max_value=30, step=1, key=K["delinq"])
                st.number_input("Years employed (0 to 10)", min_value=0, max_value=10, step=1, key=K["emp"])
                st.selectbox("Home ownership", homes, format_func=home_label, key=K["home"])
            if show_new or show_verif:
                with st.expander("More credit details (optional - typical values are used if you leave them)"):
                    e1, e2 = st.columns(2)
                    if "inq_last_6mths" in params["num"]:
                        e1.number_input("Credit enquiries, last 6 months", min_value=0, max_value=20, step=1, key=K["inq"])
                    if "pub_rec" in params["num"]:
                        e1.number_input("Public records (bankruptcies etc.)", min_value=0, max_value=20, step=1, key=K["pub"])
                    if "revol_bal" in params["num"]:
                        e1.number_input("Card balance ($)", min_value=0, step=500, key=K["rbal"])
                    if "total_acc" in params["num"]:
                        e2.number_input("Total credit accounts ever opened", min_value=0, max_value=150, step=1, key=K["tacc"])
                    if "credit_hist_years" in params["num"]:
                        e2.number_input("Credit history length (years)", min_value=0, max_value=70, step=1, key=K["hist"])
                    if show_verif:
                        e2.selectbox("Income verification", verifs, key=K["verif"])
            st.markdown("**Your approval rules**")
            st.caption("Set your risk levels. Anything in between goes to a person for review.")
            t1, t2 = st.columns(2)
            t1.number_input("Approve if default risk is at most (%)", 0.0, 100.0, step=1.0, format="%.1f", key=K["approve"])
            t2.number_input("Decline if default risk is above (%)", 0.0, 100.0, step=1.0, format="%.1f", key=K["decline"])
            submitted = st.form_submit_button("Review application", type="primary")
    if submitted:
        inp = inputs_from_state(params)
        approve_below = st.session_state[K["approve"]]
        decline_above = st.session_state[K["decline"]]
        problems = check_inputs(inp)
        if decline_above < approve_below:
            problems.append("The decline level must not be below the approve level.")
        if problems:
            st.session_state.pop("lc_review", None)
            for p in problems:
                st.error(p)
        else:
            st.session_state["lc_review"] = compute(
                inp, approve_below, decline_above, model, cal, params
            )
            st.session_state.pop("lcr_pending", None)
    r = st.session_state.get("lc_review")
    if not r:
        with result_box:
            st.info("No applicant reviewed yet. Open an applicant from Applications, or enter details below.")
        return
    with result_box:
        show_result(r, params)