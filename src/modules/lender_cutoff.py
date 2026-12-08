from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

NAME = "Cut-off and profit"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")


def usd(x):
    """Money text like $1,234 or -$1,234 (safe inside Streamlit markdown)."""
    sign = "-" if x < 0 else ""
    return f"{sign}\\${abs(x):,.0f}"


def usd_plain(x):
    """Same, for st.metric (no markdown escaping needed)."""
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


@st.cache_data
def load_test():
    return pd.read_csv(TEST_FILE, usecols=["pd_cal", "default", "profit", "loan_amnt"])


def stats_at(df, cutoff):
    """Approve every loan whose predicted default risk is at or below the cut-off."""
    approved = df[df["pd_cal"] <= cutoff]
    n = len(df)
    k = len(approved)
    return {
        "approved": k,
        "approval_rate": k / n if n else 0.0,
        "default_rate": float(approved["default"].mean()) if k else 0.0,
        "profit": float(approved["profit"].sum()) if k else 0.0,
    }


def run(profile, ctx):
    if not TEST_FILE.exists():
        return {"ok": False}
    df = load_test()
    lo = float(df["pd_cal"].quantile(0.02))
    hi = float(df["pd_cal"].max())
    grid = np.linspace(lo, hi, 80)
    rows = []
    for c in grid:
        s = stats_at(df, c)
        s["cutoff"] = float(c)
        rows.append(s)
    curve = pd.DataFrame(rows)
    best = curve.loc[curve["profit"].idxmax()]
    return {
        "ok": True,
        "df": df,
        "curve": curve,
        "lo": lo,
        "hi": hi,
        "best_cutoff": float(best["cutoff"]),
    }


def render(result):
    st.subheader("Cut-off and profit")
    if not result["ok"]:
        st.error("Portfolio data is not available right now.")
        return

    df = result["df"]
    curve = result["curve"]
    best_c = result["best_cutoff"]
    lo_pct = float(np.floor(result["lo"] * 1000) / 10)
    hi_pct = float(np.ceil(result["hi"] * 1000) / 10)

    st.write(
        "The cut-off is the highest default risk you are willing to accept. "
        "Loans at or below it are approved, loans above it are declined. "
        "Profit uses what really happened to these loans."
    )

    start_pct = min(max(20.0, lo_pct), hi_pct)
    cut_pct = st.slider(
        "Approval cut-off (maximum predicted default risk, %)",
        min_value=lo_pct,
        max_value=hi_pct,
        value=start_pct,
        step=0.1,
        key="lc_cutoff_slider",
    )
    cutoff = cut_pct / 100.0

    sel = stats_at(df, cutoff)
    all_ = stats_at(df, 1.0)
    best = stats_at(df, best_c)

    c1, c2, c3 = st.columns(3)
    c1.metric("Approval rate", f"{sel['approval_rate'] * 100:.1f}%")
    c2.metric("Default rate among approved", f"{sel['default_rate'] * 100:.1f}%")
    c3.metric("Total profit", usd_plain(sel["profit"]))

    c4, c5, c6 = st.columns(3)
    c4.metric("Loans approved", f"{sel['approved']:,}")
    c5.metric(
        "Profit vs approving everyone",
        usd_plain(sel["profit"] - all_["profit"]),
    )
    c6.metric(
        "Profit vs best cut-off",
        usd_plain(sel["profit"] - best["profit"]),
    )

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=curve["cutoff"] * 100,
            y=curve["profit"],
            mode="lines",
            line=dict(color="#4DA3FF", width=3),
            name="Total profit",
        )
    )
    fig.add_vline(
        x=best_c * 100,
        line_dash="dash",
        line_color="#2ECC71",
        annotation_text="Best",
        annotation_position="top left",
    )
    fig.add_vline(
        x=cut_pct,
        line_color="#F5A623",
        annotation_text="Yours",
        annotation_position="bottom right",
    )
    fig.update_layout(
        xaxis_title="Cut-off: maximum predicted default risk (%)",
        yaxis_title="Total profit",
        yaxis=dict(tickprefix="$", tickformat="~s"),
        margin=dict(t=30),
        showlegend=False,
    )
    st.plotly_chart(fig, width="stretch")

    st.success(
        f"Most profitable cut-off: {best_c * 100:.1f}% "
        f"(approves {best['approval_rate'] * 100:.1f}% of loans, "
        f"profit {usd(best['profit'])})."
    )
    st.caption(f"Approving every loan earns {usd(all_['profit'])}.")

    if best_c >= result["hi"] * 0.97:
        st.info(
            "On this data, declining risky loans barely raises profit. Riskier "
            "loans also pay higher interest, which offsets many of their defaults. "
            "The cut-off matters more when losses are larger or when the lender "
            "can only fund a limited number of loans."
        )

    with st.expander("Show the numbers behind the curve"):
        show = pd.DataFrame(
            {
                "Cut-off (%)": (curve["cutoff"] * 100).round(1),
                "Approval rate (%)": (curve["approval_rate"] * 100).round(1),
                "Default rate (%)": (curve["default_rate"] * 100).round(1),
                "Total profit ($)": curve["profit"].round(0),
            }
        )
        st.dataframe(
            show,
            width="stretch",
            hide_index=True,
            column_config={
                "Total profit ($)": st.column_config.NumberColumn(format="$%d"),
            },
        )