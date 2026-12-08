import streamlit as st

from src.modules import lender_overview, lender_cutoff, lender_bands

NAME = "Portfolio insights"
ENABLED = True

# (tab title, module that already draws that content)
PARTS = [
    ("Overview", lender_overview),
    ("Cut-off and profit", lender_cutoff),
    ("Risk bands and segments", lender_bands),
]


def run(profile, ctx):
    # The work is done inside each tab, so nothing to prepare here.
    return {}


def render(result):
    st.subheader("Portfolio insights")
    st.caption("For managers: how the whole loan book performs and where to set your risk policy.")

    tabs = st.tabs([title for title, _ in PARTS])
    for tab, (title, module) in zip(tabs, PARTS):
        with tab:
            try:
                module.render(module.run(None, {"results": {}}))
            except Exception as e:
                st.error(f"The '{title}' tab had a problem and was skipped. ({e})")