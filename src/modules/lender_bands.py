from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.chart_style import show

NAME = "Risk bands and segments"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")
COLS = ["pd_cal", "default", "profit", "loan_amnt", "annual_inc", "dti", "revol_util"]


@st.cache_data
def load_test():
    return pd.read_csv(TEST_FILE, usecols=COLS)


def summarise(df, band_col):
    g = df.groupby(band_col, observed=True)
    out = g.agg(
        loans=("default", "size"),
        default_rate=("default", "mean"),
        predicted_risk=("pd_cal", "mean"),
        avg_profit=("profit", "mean"),
        total_profit=("profit", "sum"),
        total_lent=("loan_amnt", "sum"),
    ).reset_index()
    out["return_on_lent"] = out["total_profit"] / out["total_lent"]
    out[band_col] = out[band_col].astype(str)
    return out


def run(profile, ctx):
    if not TEST_FILE.exists():
        return {"ok": False}
    df = load_test().copy()

    df["Risk band"] = pd.qcut(df["pd_cal"], 10, labels=[f"{i}" for i in range(1, 11)])
    df["Income band"] = pd.cut(
        df["annual_inc"],
        [0, 40000, 60000, 80000, 100000, float("inf")],
        labels=["Under $40k", "$40k-60k", "$60k-80k", "$80k-100k", "Over $100k"],
    )
    df["Card use band"] = pd.cut(
        df["revol_util"],
        [-0.1, 30, 60, 90, 200],
        labels=["0-30%", "30-60%", "60-90%", "Over 90%"],
    )
    df["Debt-to-income band"] = pd.cut(
        df["dti"],
        [-0.1, 10, 20, 30, 100],
        labels=["Under 10%", "10-20%", "20-30%", "Over 30%"],
    )

    tables = {
        name: summarise(df, name)
        for name in ["Risk band", "Income band", "Card use band", "Debt-to-income band"]
    }
    return {"ok": True, "tables": tables}


def money(x):
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def show_table(t, band_col):
    table = pd.DataFrame(
        {
            band_col: t[band_col],
            "Loans": t["loans"].map(lambda v: f"{v:,}"),
            "Actual default rate": t["default_rate"].map(lambda v: f"{v * 100:.1f}%"),
            "Predicted risk": t["predicted_risk"].map(lambda v: f"{v * 100:.1f}%"),
            "Average profit": t["avg_profit"].map(money),
            "Total profit": t["total_profit"].map(money),
            "Return on money lent": t["return_on_lent"].map(lambda v: f"{v * 100:.1f}%"),
        }
    )
    st.dataframe(table, width="stretch", hide_index=True)


def bar(t, x_col, y_col, y_title, y_range=None):
    d = t.copy()
    d["value"] = d[y_col] * 100
    fig = px.bar(d, x=x_col, y="value", custom_data=["loans"])
    fig.update_traces(
        hovertemplate="<b>%{x}</b><br>" + y_title + ": %{y:.1f}%<br>%{customdata[0]:,} loans<extra></extra>"
    )
    fig.update_xaxes(type="category", title=None)
    fig.update_yaxes(title=None, ticksuffix="%")
    if y_range:
        fig.update_yaxes(range=y_range)
    fig.update_layout(margin=dict(t=10))
    return fig


def render(result):
    st.subheader("Risk bands and segments")
    if not result["ok"]:
        st.error("Portfolio data is not available right now.")
        return

    st.write(
        "Where does the portfolio make and lose money? Loans are grouped by "
        "risk, income, card use and debt-to-income. "
        "Return on money lent is profit divided by the amount lent."
    )

    t = result["tables"]["Risk band"]
    st.markdown("#### Ten risk bands (1 = safest tenth, 10 = riskiest tenth)")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Actual default rate")
        show(bar(t, "Risk band", "default_rate", "Actual default rate"))
    with c2:
        st.markdown("##### Return on money lent")
        show(bar(t, "Risk band", "return_on_lent", "Return on money lent"))
    st.caption(
        "Left: defaults rise from band 1 to band 10, so the risk ranking works. "
        "Right: even the riskiest band still earns a positive return, because "
        "interest from risky borrowers covers their losses on average."
    )
    show_table(t, "Risk band")

    st.markdown("#### Segments")
    pick = st.radio(
        "Group loans by",
        ["Income band", "Card use band", "Debt-to-income band"],
        horizontal=True,
        key="lc_segment_pick",
    )
    seg = result["tables"][pick]
    st.markdown("##### Actual default rate")
    show(bar(seg, pick, "default_rate", "Actual default rate"))
    show_table(seg, pick)
    st.caption("Based on past Lending Club loans (US, USD).")