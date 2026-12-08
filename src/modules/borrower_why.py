"""Borrower 'Why this score' tab: the same SHAP reasons the lender sees, in plain words."""
import plotly.graph_objects as go
import streamlit as st

from src import lc_engine
from src.modules import borrower_score

NAME = "Why this score"
ENABLED = True

LABELS = {
    "loan_amnt": "Loan amount",
    "annual_inc": "Yearly income",
    "dti": "Debt-to-income",
    "revol_util": "Card use",
    "open_acc": "Open credit accounts",
    "fico": "FICO score",
    "delinq_2yrs": "Late payments (2 years)",
    "emp_years": "Years employed",
}

HOME_LABELS = {"MORTGAGE": "Mortgage", "OWN": "Own", "RENT": "Rent", "ANY": "Other", "NONE": "Other"}

def md(text):
    """Escape $ so Streamlit does not read dollar amounts as math."""
    return text.replace("$", "\\$")

def show(col, v):
    if col in ("loan_amnt", "annual_inc"):
        return f"${v:,.0f}"
    if col in ("dti", "revol_util"):
        return f"{v:.0f}%"
    return f"{v:,.0f}"

def strength(c):
    a = abs(c)
    if a >= 0.10:
        return "a lot"
    if a >= 0.04:
        return "somewhat"
    return "a little"

def build_items(result, medians):
    """One entry per detail the person gave: label, text, effect on risk (c)."""
    items = []
    for col, val, c in lc_engine.reasons(result):
        if abs(c) < 0.005:
            continue
        if col in LABELS:
            label = LABELS[col]
            shown = show(col, val)
            typical = show(col, medians[col])
            head = f"**{label}: {shown}** (typical borrower: {typical})"
            chart_label = f"{label} ({shown})"
        elif col.startswith("purpose_"):
            name = col[len("purpose_"):].replace("_", " ").capitalize()
            head = f"**Loan purpose: {name}**"
            chart_label = f"Purpose: {name}"
        elif col.startswith("home_ownership_"):
            raw = col[len("home_ownership_"):]
            name = HOME_LABELS.get(raw, raw.capitalize())
            head = f"**Home: {name}**"
            chart_label = f"Home: {name}"
        else:
            continue
        items.append({"col": col, "head": head, "chart": chart_label, "c": float(c)})
    return items

def run(profile, ctx):
    result = lc_engine.score(profile)
    rules = borrower_score.load_rules()
    try:
        _, _, params = lc_engine.load_assets()
        items = build_items(result, params["medians"])
    except Exception:
        items = None                      # explanation unavailable: say so, do not guess
    return {
        "items": items,
        "decision": borrower_score.decide(result["pd"], rules),
        "risk": result["pd"],
        "fico_given": profile.get("fico") is not None,
    }

def render(result):
    items = result["items"]
    decision = result["decision"]

    st.subheader("What influenced your result")

    if items is None:
        st.info(
            "The explanation is not available right now, so nothing is shown here instead of a guess. "
            "Your score and default risk on the Score page are not affected."
        )
        return

    if decision == "Approve":
        st.caption("A lender using this model would likely approve this loan. These details shaped the estimate.")
    elif decision == "Review":
        st.caption("A lender using this model might send this loan for review. These are the main reasons.")
    else:
        st.caption("A lender using this model might decline this loan. These are the main reasons.")
    st.caption(
        "These are the same reasons a lender using this model would see. "
        "Each detail is compared with a typical past borrower."
    )

    hurting = sorted([i for i in items if i["c"] > 0], key=lambda i: -i["c"])[:3]
    helping = sorted([i for i in items if i["c"] < 0], key=lambda i: i["c"])[:3]

    st.markdown("#### Details that raised your estimated risk")
    if hurting:
        for i in hurting:
            st.markdown(md(f"- {i['head']} raised your estimated risk {strength(i['c'])}."))
    else:
        st.write("Nothing in your details pushes your risk up noticeably.")

    st.markdown("#### Details that lowered your estimated risk")
    if helping:
        for i in helping:
            st.markdown(md(f"- {i['head']} lowered your estimated risk {strength(i['c'])}."))
    else:
        st.write("Nothing in your details lowers your risk noticeably.")

    st.caption(
        "This shows how the model used each detail for this estimate. "
        "It does not prove that a detail caused any real-life outcome."
    )

    if not result["fico_given"]:
        st.caption("You did not enter a FICO score, so a typical value was used for it.")

    top = sorted(items, key=lambda i: abs(i["c"]), reverse=True)[:8][::-1]
    if top:
        fig = go.Figure(go.Bar(
            x=[i["c"] for i in top],
            y=[i["chart"] for i in top],
            orientation="h",
            marker_color=["#d9534f" if i["c"] > 0 else "#2ca25f" for i in top],
            text=["raises risk" if i["c"] > 0 else "lowers risk" for i in top],   # words as well as colour
            textposition="auto",
        ))
        fig.update_layout(
            title="How much each detail moved your estimated default risk",
            xaxis_title="Lowers risk  <  0  >  Raises risk",
            margin=dict(t=40), height=370,
        )
        st.plotly_chart(fig, width="stretch")
        st.caption(
            "Red bars push your estimate up, green bars push it down. A longer bar means a bigger effect "
            "compared with a typical borrower."
        )

    if "Improve" in borrower_score._available_pages():
        if st.button("Try an improvement scenario", key="why_go_improve"):
            st.session_state["_goto"] = "Improve"
            st.rerun()