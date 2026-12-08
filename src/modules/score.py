import streamlit as st

from src import engine
from src.scoring import band, score as to_score

NAME = "Score"
ENABLED = True  # set False to switch this module off safely

# Simple outlook cut-offs for now. Phase 9 replaces this with loan-type rules.
LIKELY_FROM = 700
BORDERLINE_FROM = 600


def run(profile, ctx):
    prob = engine.predict_prob(profile, ctx)
    value = to_score(prob)
    b = band(value)
    if value >= LIKELY_FROM:
        outlook = "Likely"
    elif value >= BORDERLINE_FROM:
        outlook = "Borderline"
    else:
        outlook = "Unlikely"
    return {
        "probability": prob,
        "score": value,
        "band": b["name"],
        "risk": b["risk"],
        "outlook": outlook,
    }


def render(result):
    c1, c2, c3 = st.columns(3)
    c1.metric("Estimated score", result["score"])
    c2.metric("Band", result["band"])
    c3.metric("Risk of 90+ days late (2 yrs)", f"{result['probability'] * 100:.1f}%")

    st.progress(min(max((result["score"] - 300) / 600, 0.0), 1.0))
    st.caption("Scale: 300 (highest risk) to 900 (lowest risk). " + result["risk"] + ".")

    message = f"General approval outlook: **{result['outlook']}** (typical lender view, varies by lender)"
    if result["outlook"] == "Likely":
        st.success(message)
    elif result["outlook"] == "Borderline":
        st.warning(message)
    else:
        st.error(message)

    st.info(
        "This is a CIBIL-style ESTIMATE, not the official CIBIL score. "
        "It shows how a typical lender might see you, not any one bank."
    )