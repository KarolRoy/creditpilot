"""Borrower Score tab, built on the shared Lending Club engine."""
import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from src import lc_engine, lc_score

NAME = "Score"
ENABLED = True

ROOT = Path(__file__).resolve().parent.parent.parent
RULES_FILE = ROOT / "config" / "business_rules.json"

DEFAULT_RULES = {"approve_if_risk_at_most_pct": 15.0, "decline_if_risk_above_pct": 25.0}

# Names used in the downloadable report.
FIELD_LABELS = {
    "annual_inc": "Yearly income",
    "emp_years": "Years employed",
    "home_ownership": "Home",
    "fico": "FICO score",
    "open_acc": "Open credit accounts",
    "delinq_2yrs": "Late payments (2 years)",
    "dti": "Debt-to-income (%)",
    "revol_util": "Card use (%)",
    "loan_amnt": "Loan amount",
    "purpose": "Loan purpose",
}
MONEY_FIELDS = ("annual_inc", "loan_amnt")

# Pages this tab can send the person to, and what each button says.
NEXT_PAGES = [
    ("Why this score", "Understand my score"),
    ("Improve", "Try an improvement scenario"),
]


def load_rules():
    try:
        with open(RULES_FILE) as f:
            rules = json.load(f)
        return {
            "approve_if_risk_at_most_pct": float(rules["approve_if_risk_at_most_pct"]),
            "decline_if_risk_above_pct": float(rules["decline_if_risk_above_pct"]),
        }
    except Exception:
        return dict(DEFAULT_RULES)


def decide(risk, rules):
    pct = risk * 100.0
    if pct <= rules["approve_if_risk_at_most_pct"]:
        return "Approve"
    if pct > rules["decline_if_risk_above_pct"]:
        return "Decline"
    return "Review"


def _factor_name(col):
    if col in FIELD_LABELS:
        return FIELD_LABELS[col].split(" (")[0]
    if col.startswith("purpose_"):
        return "Loan purpose: " + col[len("purpose_"):].replace("_", " ").capitalize()
    if col.startswith("home_ownership_"):
        return "Home: " + col[len("home_ownership_"):].capitalize()
    return None


def top_factors(engine_result, n=3):
    """Biggest details pushing estimated risk up and down. Empty lists if unavailable."""
    try:
        items = []
        for col, _val, c in lc_engine.reasons(engine_result):
            name = _factor_name(col)
            if name and abs(c) >= 0.005:
                items.append((name, float(c)))
        up = [name for name, c in sorted(items, key=lambda t: -t[1]) if c > 0][:n]
        down = [name for name, c in sorted(items, key=lambda t: t[1]) if c < 0][:n]
        return up, down
    except Exception:
        return None, None


def run(profile, ctx):
    result = lc_engine.score(profile)
    value = lc_score.risk_to_score(result["pd"])
    rules = load_rules()
    up, down = top_factors(result)
    return {
        "profile": profile,
        "risk": result["pd"],
        "score": value,
        "band": lc_score.band_of(value),
        "decision": decide(result["pd"], rules),
        "rules": rules,
        "fico_given": profile.get("fico") is not None,
        "factors_up": up,
        "factors_down": down,
        "made_on": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def _show_value(key, v):
    if v is None:
        return "Not provided (a typical value was used)"
    if isinstance(v, str):
        return v.replace("_", " ").capitalize()
    if key in MONEY_FIELDS:
        return f"${v:,.0f}"
    return f"{v:,.1f}".rstrip("0").rstrip(".")


def report_text(result):
    """Plain-text report of this assessment: inputs, result, main factors, limits."""
    rules = result["rules"]
    lines = [
        "CREDITPILOT - ASSESSMENT REPORT",
        f"Date: {result['made_on']}",
        "",
        "RESULT (an estimate, not a decision)",
        f"  CreditPilot score: {result['score']} (scale 300 to 900, higher is lower risk)",
        f"  Band: {result['band']}",
        f"  Estimated default risk: {result['risk'] * 100:.1f}%",
        f"  Suggested decision: {result['decision']} "
        f"(rule used: approve if risk is at most {rules['approve_if_risk_at_most_pct']:.0f}%, "
        f"decline if above {rules['decline_if_risk_above_pct']:.0f}%, otherwise review)",
        "",
        "INFORMATION USED",
    ]
    for key, label in FIELD_LABELS.items():
        if key in result["profile"]:
            lines.append(f"  {label}: {_show_value(key, result['profile'][key])}")
    lines += ["", "WHAT INFLUENCED THE RESULT"]
    if result["factors_up"] is None:
        lines.append("  An explanation was not available for this assessment.")
    else:
        lines.append("  Pushed estimated risk up: " + (", ".join(result["factors_up"]) or "nothing noticeable"))
        lines.append("  Pushed estimated risk down: " + (", ".join(result["factors_down"]) or "nothing noticeable"))
        lines.append("  This shows how the model used each detail. It does not prove what caused an outcome.")
    lines += [
        "",
        "LIMITATIONS",
        "  - US-style estimate built on historical Lending Club loans (USD, 2013-2014).",
        "  - It is NOT a CIBIL score or an official FICO score.",
        "  - It does not guarantee approval or rejection. A real lender may use other information and rules.",
        "  - The model has modest predictive power. Use it as guidance only.",
    ]
    try:
        cfg = lc_score.load_config()
        version = cfg.get("model_version") or cfg.get("version")
        if version:
            lines.append(f"  - Score setup version: {version}")
    except Exception:
        pass
    return "\n".join(lines) + "\n"


def _available_pages():
    try:
        from src.registry import BORROWER_MODULES
        return {m.NAME for m in BORROWER_MODULES if m.ENABLED}
    except Exception:
        return set()


def render(result):
    st.subheader("Your estimate")
    st.caption("CreditPilot estimate - US-style, built on Lending Club loans. Not a CIBIL or official FICO score.")

    # 1. Main result
    c1, c2, c3 = st.columns(3)
    c1.metric("CreditPilot score", result["score"])
    c2.metric("Band", result["band"])
    c3.metric("Estimated default risk", f"{result['risk'] * 100:.1f}%")

    st.progress(min(max((result["score"] - 300) / 600, 0.0), 1.0))
    st.caption("Scale: 300 (highest risk) to 900 (lowest risk).")

    # 2. What it means
    out_of = result["risk"] * 100
    st.markdown(
        f"**What this means:** about {out_of:.0f} in every 100 loans like yours were not repaid in the past data."
    )
    st.caption(
        "The score and the default risk are the same estimate shown two ways: "
        "default risk is the model's probability, and the score is that probability on a 300 to 900 scale."
    )

    # 3. Suggested outcome
    d = result["decision"]
    st.markdown("#### Suggested decision")
    if d == "Approve":
        st.success("Approve - a lender using this model's rule would likely approve this loan.")
    elif d == "Review":
        st.warning("Review - a lender using this model's rule would likely send this loan to a person.")
    else:
        st.error("Decline - a lender using this model's rule would likely decline this loan.")

    rules = result["rules"]
    st.caption(
        f"Rule used (an assumption, not a real bank's rule): approve if the chance of default is at most "
        f"{rules['approve_if_risk_at_most_pct']:.0f}%, decline if above "
        f"{rules['decline_if_risk_above_pct']:.0f}%, otherwise review. "
        "A real lender may also use other information and policies."
    )
    if not result["fico_given"]:
        st.caption("You did not enter a FICO score, so a typical value was used.")

    # 4. Next actions - each one goes somewhere real
    st.markdown("#### What next?")
    available = _available_pages()
    targets = [(page, label) for page, label in NEXT_PAGES if page in available]
    cols = st.columns(len(targets) + 1)
    for col, (page, label) in zip(cols, targets):
        if col.button(label, key=f"score_go_{page}"):
            st.session_state["_goto"] = page
            st.rerun()
    cols[-1].download_button(
        "Download report",
        report_text(result),
        file_name=f"creditpilot_report_{result['made_on'][:10]}.txt",
        mime="text/plain",
        key="score_report",
    )

    st.info(
        "This is a US-style estimate built on Lending Club loans (USD). "
        "It is NOT a CIBIL score and not any one lender's decision."
    )