"""
Why-chart module: shows which of the user's inputs raised or lowered their
risk, using SHAP values (TreeSHAP, computed by XGBoost itself).
"""
import joblib
import plotly.graph_objects as go
import streamlit as st
import xgboost as xgb

from src import engine

NAME = "Why this score"
ENABLED = True  # set False to switch this module off safely

# Plain-language names. Unknown feature names fall back to a tidied version.
LABELS = {
    "utilisation": "Credit card limit used",
    "age": "Age",
    "late_30_59": "Times 30-59 days late",
    "debt_ratio": "Loan payments vs income",
    "monthly_income": "Monthly income",
    "open_lines": "Open loans and cards",
    "late_90": "Times 90+ days late",
    "real_estate_loans": "Home / property loans",
    "late_60_89": "Times 60-89 days late",
    "dependents": "Dependents",
    "income_missing": "Income not given",
    "total_late": "All late payments combined",
    "income_per_person": "Income per household member",
}

# Shown for explanation only. Never used in the plain-language sentences,
# because the user cannot (and should not) change them.
NOT_ACTIONABLE = {"age", "dependents"}


def _show_value(feature, profile, row_value):
    """The value the user typed, in friendly form."""
    income = profile["monthly_income_inr"]
    shown = {
        "utilisation": lambda: f"{profile['utilisation_pct']:.0f}%",
        "age": lambda: f"{profile['age']}",
        "late_30_59": lambda: f"{profile['late_30_59']}",
        "late_60_89": lambda: f"{profile['late_60_89']}",
        "late_90": lambda: f"{profile['late_90']}",
        "total_late": lambda: str(
            profile["late_30_59"] + profile["late_60_89"] + profile["late_90"]
        ),
        "debt_ratio": lambda: f"{profile['monthly_debt_inr'] / income * 100:.0f}% of income",
        "monthly_income": lambda: f"₹{income:,.0f}",
        "income_per_person": lambda: "from income and dependents",
        "open_lines": lambda: f"{profile['open_lines']}",
        "real_estate_loans": lambda: f"{profile['real_estate_loans']}",
        "dependents": lambda: f"{profile['dependents']}",
    }
    if feature in shown:
        return shown[feature]()
    return f"{row_value:.2f}"


def _find_tree_model(obj, depth=0):
    """Dig through wrappers (pipeline, calibrator) to find the XGBoost model."""
    if obj is None or depth > 6:
        return None
    if hasattr(obj, "get_booster"):
        return obj
    if hasattr(obj, "named_steps"):
        return _find_tree_model(list(obj.named_steps.values())[-1], depth + 1)
    for name in ("estimator", "base_estimator"):
        found = _find_tree_model(getattr(obj, name, None), depth + 1)
        if found is not None:
            return found
    for cc in getattr(obj, "calibrated_classifiers_", []):
        found = _find_tree_model(cc, depth + 1)
        if found is not None:
            return found
    return None


@st.cache_resource
def _load_tree_model():
    path = engine.MODELS_DIR / "risk_model.joblib"
    if path.exists():
        return _find_tree_model(joblib.load(path))
    return None


def run(profile, ctx):
    tree = _load_tree_model() or _find_tree_model(ctx["model"])
    if tree is None:
        raise RuntimeError("Could not find the XGBoost model inside the saved files.")

    x = engine.make_model_row(profile, ctx["params"])
    contribs = tree.get_booster().predict(
        xgb.DMatrix(x), pred_contribs=True, validate_features=False
    )[0]
    values = contribs[:-1]  # last number is the model's starting point, not a factor

    items = []
    for col, shap_value, row_value in zip(x.columns, values, x.iloc[0].values):
        items.append(
            {
                "feature": col,
                "label": LABELS.get(col, col.replace("_", " ").capitalize()),
                "shap": float(shap_value),
                "shown": _show_value(col, profile, row_value),
            }
        )
    items.sort(key=lambda d: abs(d["shap"]), reverse=True)

    sentences = []
    for d in items:
        if len(sentences) == 3:
            break
        if d["feature"] in NOT_ACTIONABLE or abs(d["shap"]) < 0.01:
            continue
        direction = "raised" if d["shap"] > 0 else "lowered"
        sentences.append(f"**{d['label']}** ({d['shown']}) {direction} your risk.")
    if not sentences:
        sentences.append("No single factor stands out. Your inputs are fairly balanced.")

    return {"items": items, "sentences": sentences}


def render(result):
    st.subheader("What drove your result")
    for s in result["sentences"]:
        st.markdown("- " + s)

    top = result["items"][:8]
    fig = go.Figure(
        go.Bar(
            x=[d["shap"] for d in top],
            y=[f"{d['label']} ({d['shown']})" for d in top],
            orientation="h",
            marker_color=["#d9534f" if d["shap"] > 0 else "#2e9e5b" for d in top],
        )
    )
    fig.update_layout(
        height=60 + 45 * len(top),
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis_title="Lowers risk (green, left)  |  Raises risk (red, right)",
        yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Bars show how much each input pushed your risk up or down. "
        "Age and dependents are shown for explanation only. They are not things "
        "you can or should change."
    )