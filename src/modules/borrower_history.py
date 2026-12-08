"""Borrower History: assessments saved for this session, with reports and side-by-side compare.
Not a sidebar page. app.py opens it from the top-right Menu button.
Nothing is shown unless an assessment was really run and kept in this session.
save() is called by app.py once per new profile with the Score result (inputs, score, risk,
factors, date). render() draws the page.
"""
import pandas as pd
import streamlit as st

from src.modules import borrower_score

KEY = "bf_history"
MAX_KEPT = 10


def _history():
    return st.session_state.setdefault(KEY, [])


def save(score):
    """Keep one Score result. The same profile twice in a row is not added again."""
    history = _history()
    if isinstance(score, dict) and score.get("score") is not None:
        if not history or history[-1].get("profile") != score.get("profile"):
            history.append(score)
            del history[:-MAX_KEPT]


def _label(history, i):
    r = history[i]
    return f"#{i + 1} - {r['made_on']} - score {r['score']} ({r['band']})"


def _risk(r):
    return f"{r['risk'] * 100:.1f}%"


def _compare_table(a, b):
    rows = [
        ("CreditPilot score", str(a["score"]), str(b["score"])),
        ("Band", a["band"], b["band"]),
        ("Estimated default risk", _risk(a), _risk(b)),
        ("Suggested decision", a["decision"], b["decision"]),
    ]
    for key, label in borrower_score.FIELD_LABELS.items():
        va = borrower_score._show_value(key, a["profile"].get(key))
        vb = borrower_score._show_value(key, b["profile"].get(key))
        rows.append((label, va, vb))
    df = pd.DataFrame(rows, columns=["", "Assessment A", "Assessment B"])
    df["Changed"] = ["Yes" if x != y else "" for x, y in zip(df["Assessment A"], df["Assessment B"])]
    return df


def render(start_assessment=None):
    st.subheader("Your assessments")
    if st.button("Back", key="hist_back"):
        st.session_state["show_history"] = False
        st.rerun()
    history = _history()

    if not history:
        st.info("No assessments yet, so there is nothing to show here. Start your first assessment.")
        if start_assessment and st.button("Start credit assessment", key="hist_start"):
            start_assessment()
        return

    st.caption(
        "Saved only for this session. Closing the browser tab or restarting the app clears them, "
        "so download a report if you want to keep one. Up to the last "
        f"{MAX_KEPT} are kept."
    )

    order = list(range(len(history) - 1, -1, -1))        # newest first
    table = pd.DataFrame([
        {
            "#": i + 1,
            "Date": history[i]["made_on"],
            "Score": history[i]["score"],
            "Band": history[i]["band"],
            "Estimated default risk": _risk(history[i]),
            "Suggested decision": history[i]["decision"],
        }
        for i in order
    ])
    st.dataframe(table, hide_index=True)

    st.markdown("#### Download a report")
    pick = st.selectbox(
        "Assessment", order, format_func=lambda i: _label(history, i), key="hist_pick"
    )
    rec = history[pick]
    stamp = rec["made_on"].replace(" ", "_").replace(":", "")
    st.download_button(
        "Download report",
        borrower_score.report_text(rec),
        file_name=f"creditpilot_report_{stamp}.txt",
        mime="text/plain",
        key="hist_dl",
    )
    st.caption(
        "The report has the inputs used, score, estimated default risk, date, main factors, "
        "score setup version where available, and the limitations."
    )

    st.markdown("#### Compare two assessments")
    if len(history) < 2:
        st.caption("Complete a second assessment to compare it with this one.")
    else:
        c1, c2 = st.columns(2)
        a_i = c1.selectbox("Assessment A", order, index=1,
                           format_func=lambda i: _label(history, i), key="hist_a")
        b_i = c2.selectbox("Assessment B", order, index=0,
                           format_func=lambda i: _label(history, i), key="hist_b")
        if a_i == b_i:
            st.caption("Pick two different assessments to compare.")
        else:
            a, b = history[a_i], history[b_i]
            st.dataframe(_compare_table(a, b), hide_index=True)
            diff = b["score"] - a["score"]
            st.caption(f"Score difference (B minus A): {diff:+d} points.")

    st.caption(
        "US-style estimates built on historical Lending Club loans. Not a CIBIL or official FICO score."
    )