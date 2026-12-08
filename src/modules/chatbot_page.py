import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chatbot.rag import answer

SUGGESTIONS = {
    "borrower": ["How can I improve my score?",
                 "How do I spot a loan scam?",
                 "Something in the app is not working"],
    "lender": ["How do I read an applicant's result?",
               "What do the risk bands mean?",
               "Something in the app is not working"],
    "admin": ["What can an admin do?",
              "How accurate is the model?",
              "Something in the app is not working"],
}


def _ask_suggestion(question: str):
    st.session_state["pending_question"] = question


def _show_sources(sources):
    if sources:
        st.caption("Sources: " + "; ".join(sources))


def render():
    st.subheader("Ask CreditPilot")
    st.caption("Educational answers from the Learn content. Not financial advice.")

    role = st.session_state.get("user", {}).get("role")
    hist = st.session_state.setdefault("chat_history", [])

    for m in hist:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            _show_sources(m.get("sources"))

    suggestions = SUGGESTIONS.get(str(role).lower(), [])
    typed = st.chat_input("Ask a question about CreditPilot")
    q = typed or st.session_state.pop("pending_question", None)

    # suggestion buttons show only before the first question
    if not hist and not q:
        for i, text in enumerate(suggestions):
            st.button(text, key=f"suggestion_{i}", on_click=_ask_suggestion, args=(text,))

    if q:
        with st.chat_message("user"):
            st.markdown(q)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                r = answer(q, hist, role=role)
            st.markdown(r["answer"])
            _show_sources(r["sources"])
        hist += [{"role": "user", "content": q},
                 {"role": "assistant", "content": r["answer"], "sources": r["sources"]}]