from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

NAME = "Overview"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")


@st.cache_data
def load_test():
    return pd.read_csv(TEST_FILE)


def run(profile, ctx):
    if not TEST_FILE.exists():
        return {"ok": False}
    df = load_test()
    summary = {
        "loans": int(len(df)),
        "default_rate": float(df["default"].mean()),
        "total_profit": float(df["profit"].sum()),
        "avg_loan": float(df["loan_amnt"].mean()),
        "avg_profit": float(df["profit"].mean()),
        "avg_pd": float(df["pd_cal"].mean()),
    }
    by_purpose = (
        df.groupby("purpose")
        .agg(
            loans=("default", "size"),
            actual=("default", "mean"),
            predicted=("pd_cal", "mean"),
        )
        .reset_index()
        .sort_values("actual", ascending=False)
    )
    return {"ok": True, "summary": summary, "by_purpose": by_purpose}


def render(result):
    st.subheader("Portfolio dashboard")
    if not result["ok"]:
        st.error("Lender data is not available right now.")
        return

    s = result["summary"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Loans", f"{s['loans']:,}")
    c2.metric("Default rate", f"{s['default_rate'] * 100:.1f}%")
    c3.metric("Average loan", f"${s['avg_loan']:,.0f}")
    c4, c5, c6 = st.columns(3)
    c4.metric("Total profit", f"${s['total_profit']:,.0f}")
    c5.metric("Profit per loan", f"${s['avg_profit']:,.0f}")
    c6.metric("Predicted risk", f"{s['avg_pd'] * 100:.1f}%")
    st.caption(
        "Profit = money repaid and recovered minus the amount lent. "
        "Predicted risk matching the default rate means the estimates are reliable."
    )

    bp = result["by_purpose"]
    st.markdown("#### Default rate by loan purpose")
    plot_df = bp.melt(
        id_vars=["purpose", "loans"],
        value_vars=["actual", "predicted"],
        var_name="type",
        value_name="rate",
    )
    plot_df["type"] = plot_df["type"].map({"actual": "Actual", "predicted": "Predicted"})
    plot_df["rate"] = plot_df["rate"] * 100
    plot_df["purpose"] = plot_df["purpose"].str.replace("_", " ").str.capitalize()
    fig = px.bar(
        plot_df, x="purpose", y="rate", color="type", barmode="group",
        labels={"rate": "Default rate (%)", "purpose": ""},
        hover_data={"loans": True},
    )
    fig.update_layout(legend_title_text="", margin=dict(t=10))
    st.plotly_chart(fig, width="stretch")
    st.caption("Small groups such as wedding or renewable energy are less reliable.")