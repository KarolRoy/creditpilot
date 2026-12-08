from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.chart_style import show
from src.grades import grade_column, grade_names, load_grades

NAME = "Risk grades"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")
COLS = ["pd_cal", "default", "profit", "loan_amnt"]


@st.cache_data
def load_test():
    return pd.read_csv(TEST_FILE, usecols=COLS)


def money(x):
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def run(profile, ctx):
    if not TEST_FILE.exists():
        return {"ok": False}
    df = load_test().copy()
    df["Grade"] = grade_column(df["pd_cal"])

    g = df.groupby("Grade", observed=True)
    t = g.agg(
        loans=("default", "size"),
        default_rate=("default", "mean"),
        predicted_risk=("pd_cal", "mean"),
        avg_profit=("profit", "mean"),
        total_profit=("profit", "sum"),
        total_lent=("loan_amnt", "sum"),
    ).reset_index()
    t["Grade"] = t["Grade"].astype(str)
    t["share"] = t["loans"] / t["loans"].sum()
    t["return_on_lent"] = t["total_profit"] / t["total_lent"]

    rising = bool(t["default_rate"].is_monotonic_increasing)
    return {"ok": True, "table": t, "rising": rising}


def bar(t, y_col, y_title):
    d = t.copy()
    d["value"] = d[y_col] * 100
    fig = px.bar(d, x="Grade", y="value", custom_data=["loans"])
    fig.update_traces(
        hovertemplate="<b>Grade %{x}</b><br>" + y_title + ": %{y:.1f}%<br>%{customdata[0]:,} loans<extra></extra>"
    )
    fig.update_xaxes(type="category", title=None)
    fig.update_yaxes(title=None, ticksuffix="%")
    fig.update_layout(margin=dict(t=10))
    return fig


def render(result):
    st.subheader("Risk grades")
    if not result["ok"]:
        st.error("Portfolio data is not available right now.")
        return

    st.write(
        "Every loan gets a grade from A (safest) to E (riskiest), based on its "
        "predicted default risk. The cut-offs are an assumption stored in "
        "config\\risk_grades.json."
    )

    cuts = []
    prev = 0.0
    for g in load_grades():
        if g["max_risk_pct"] is None:
            cuts.append(f"{g['grade']}: above {prev:.0f}%")
        else:
            cuts.append(f"{g['grade']}: up to {g['max_risk_pct']:.0f}%")
            prev = g["max_risk_pct"]
    st.caption("Grade cut-offs on predicted default risk. " + "  |  ".join(cuts))

    t = result["table"]
    if result["rising"]:
        st.success("Actual default rate rises from grade A to the last grade, so the grades rank risk correctly.")
    else:
        st.warning("Actual default rate does not rise at every step. Check the cut-offs.")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Actual default rate by grade")
        show(bar(t, "default_rate", "Actual default rate"))
    with c2:
        st.markdown("#### Share of loans by grade")
        show(bar(t, "share", "Share of loans"))

    table = pd.DataFrame(
        {
            "Grade": t["Grade"],
            "Loans": t["loans"].map(lambda v: f"{v:,}"),
            "Share of loans": t["share"].map(lambda v: f"{v * 100:.1f}%"),
            "Actual default rate": t["default_rate"].map(lambda v: f"{v * 100:.1f}%"),
            "Predicted risk": t["predicted_risk"].map(lambda v: f"{v * 100:.1f}%"),
            "Average profit": t["avg_profit"].map(money),
            "Total profit": t["total_profit"].map(money),
            "Return on money lent": t["return_on_lent"].map(lambda v: f"{v * 100:.1f}%"),
        }
    )
    st.dataframe(table, width="stretch", hide_index=True)
    st.caption("Based on past Lending Club loans (US, USD), held-out test set.")