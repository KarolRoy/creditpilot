import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

NAME = "Batch upload"
ENABLED = True

TEST_FILE = Path("data/clean/lc_test.csv")
REQUIRED = ["loan_amnt", "annual_inc", "fico", "purpose", "home_ownership"]
OPTIONAL = ["dti", "revol_util", "open_acc", "delinq_2yrs", "emp_years"]
# Extra optional columns the new model can use. Blanks get typical values.
EXTRA_NUM = ["inq_last_6mths", "pub_rec", "revol_bal", "total_acc", "credit_hist_years"]
MAX_ROWS = 100000
CHUNK = 5000          # rows scored at a time, so a progress bar can move
DECISIONS = ["Approve", "Review", "Decline", "Invalid row"]

@st.cache_resource
def load_assets():
    model = joblib.load("models/lc_model.joblib")
    cal = joblib.load("models/lc_model_calibrated.joblib")
    with open("models/lc_prep_params.json") as f:
        params = json.load(f)
    return model, cal, params

def calibrate(cal, raw):
    """Raw XGBoost risk -> default probability with the sigmoid (Platt) calibrator.
    Works for one number or a list/array. Same maths as src\\lc_engine.py."""
    p = np.clip(np.asarray(raw, dtype=float), 1e-6, 1 - 1e-6)
    x = np.log(p / (1 - p)).reshape(-1, 1)
    return cal.predict_proba(x)[:, 1]

@st.cache_data
def average_loss_fraction():
    df = pd.read_csv(TEST_FILE, usecols=["default", "profit", "loan_amnt"])
    d = df[df["default"] == 1]
    return float((-d["profit"] / d["loan_amnt"]).mean())

@st.cache_data
def sample_file_bytes():
    """200 real past loans plus 4 deliberately bad rows."""
    cols = REQUIRED + OPTIONAL
    df = pd.read_csv(TEST_FILE, usecols=cols).sample(200, random_state=1)
    bad = pd.DataFrame([
        {"loan_amnt": 10000, "annual_inc": 0, "fico": 700, "purpose": "car",
         "home_ownership": "RENT", "dti": 10, "revol_util": 30, "open_acc": 8,
         "delinq_2yrs": 0, "emp_years": 3},
        {"loan_amnt": 10000, "annual_inc": 50000, "fico": 700, "purpose": "spaceship",
         "home_ownership": "RENT", "dti": 10, "revol_util": 30, "open_acc": 8,
         "delinq_2yrs": 0, "emp_years": 3},
        {"loan_amnt": -500, "annual_inc": 50000, "fico": 700, "purpose": "car",
         "home_ownership": "OWN", "dti": 10, "revol_util": 30, "open_acc": 8,
         "delinq_2yrs": 0, "emp_years": 3},
        {"loan_amnt": 10000, "annual_inc": 50000, "fico": 1000, "purpose": "car",
         "home_ownership": "OWN", "dti": 10, "revol_util": 30, "open_acc": 8,
         "delinq_2yrs": 0, "emp_years": 3},
    ])
    out = pd.concat([df[cols], bad[cols]], ignore_index=True)
    return out.to_csv(index=False).encode("utf-8")

def template_bytes():
    cols = REQUIRED + OPTIONAL
    row = {"loan_amnt": 12000, "annual_inc": 60000, "fico": 690,
           "purpose": "debt_consolidation", "home_ownership": "RENT",
           "dti": 18, "revol_util": 50, "open_acc": 10, "delinq_2yrs": 0,
           "emp_years": 5}
    return pd.DataFrame([row])[cols].to_csv(index=False).encode("utf-8")

def check_rows(df, params):
    """Return a Series with one text reason per row ('' means the row is fine)."""
    purposes = {c[len("purpose_"):] for c in params["columns"] if c.startswith("purpose_")}
    homes = {c[len("home_ownership_"):] for c in params["columns"] if c.startswith("home_ownership_")}
    why = pd.Series("", index=df.index)

    def flag(mask, text):
        why[mask] = why[mask] + text + "; "

    flag(df["loan_amnt"].isna() | (df["loan_amnt"] <= 0), "loan amount must be above 0")
    flag(df["annual_inc"].isna() | (df["annual_inc"] <= 0), "income must be above 0")
    flag(df["fico"].isna() | ~df["fico"].between(300, 850), "FICO must be 300 to 850")
    flag(df["dti"].notna() & ~df["dti"].between(0, 100), "debt-to-income must be 0 to 100")
    flag(df["revol_util"].notna() & ~df["revol_util"].between(0, 150), "card use must be 0 to 150")
    flag(df["delinq_2yrs"].notna() & (df["delinq_2yrs"] < 0), "late payments cannot be negative")
    flag(df["emp_years"].notna() & ~df["emp_years"].between(0, 10), "years employed must be 0 to 10")
    flag(df["open_acc"].notna() & (df["open_acc"] < 0), "open accounts cannot be negative")
    flag(~df["purpose"].isin(purposes), "unknown loan purpose")
    flag(~df["home_ownership"].isin(homes), "unknown home ownership")
    for c in EXTRA_NUM:
        if c in params["num"] and c in df.columns:
            flag(df[c].notna() & (df[c] < 0), c.replace("_", " ") + " cannot be negative")
    if "_verif_bad" in df.columns:
        flag(df["_verif_bad"], "unknown income verification")
    return why.str.rstrip("; ")

def prepare_batch(raw, params):
    """Clean the uploaded table and check every row. Does not score anything.

    Returns (prep, missing_columns). prep is None when a required column is missing."""
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing_cols = [c for c in REQUIRED if c not in df.columns]
    if missing_cols:
        return None, missing_cols

    for c in OPTIONAL:
        if c not in df.columns:
            df[c] = float("nan")
    for c in ["loan_amnt", "annual_inc", "fico"] + OPTIONAL:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["purpose"] = df["purpose"].astype(str).str.strip().str.lower()
    df["home_ownership"] = df["home_ownership"].astype(str).str.strip().str.upper()

    # Extra optional numeric columns the model uses (blank -> typical value later)
    extra_num = [c for c in EXTRA_NUM if c in params["num"]]
    for c in extra_num:
        if c not in df.columns:
            df[c] = float("nan")
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # Optional income verification column
    has_verif = "verification_status" in params["cat"]
    if has_verif:
        allowed = {c[len("verification_status_"):] for c in params["columns"]
                   if c.startswith("verification_status_")}
        lookup = {a.lower(): a for a in allowed}
        if "verification_status" not in df.columns:
            df["verification_status"] = float("nan")
        s = df["verification_status"].astype(str).str.strip().str.lower()
        blank = s.isin(["nan", "", "none"])
        df["verification_status"] = s.map(lookup)
        df["_verif_bad"] = (~blank) & df["verification_status"].isna()

    why = check_rows(df, params)
    ok = why == ""
    fill_cols = OPTIONAL + extra_num
    return {
        "df": df, "why": why, "ok": ok, "extra_num": extra_num, "has_verif": has_verif,
        "filled": int(df.loc[ok, fill_cols].isna().any(axis=1).sum()),
        "requested": float(df.loc[ok, "loan_amnt"].sum()),
    }, []


def score_prepared(raw, prep, params, model, cal, lgd, approve_below, decline_above, progress=None):
    """Score the valid rows. Returns the results table (invalid rows are kept and marked)."""
    df, why, ok = prep["df"], prep["why"], prep["ok"]
    fill_cols = OPTIONAL + prep["extra_num"]

    out = raw.copy()
    out["Default risk (%)"] = float("nan")
    out["Expected loss ($)"] = float("nan")
    out["Decision"] = "Invalid row"
    out["Note"] = why

    if ok.any():
        good = df.loc[ok].copy()
        for c in fill_cols:
            good[c] = good[c].fillna(params["medians"][c])
        if prep["has_verif"]:
            default_v = params.get("cat_defaults", {}).get("verification_status", "unknown")
            good["verification_status"] = good["verification_status"].fillna(default_v)
        X = good[params["num"] + params["cat"]]
        X = pd.get_dummies(X, columns=params["cat"])
        X = X.reindex(columns=params["columns"], fill_value=0).astype(float)
        parts = []
        for start in range(0, len(X), CHUNK):
            parts.append(model.predict_proba(X.iloc[start:start + CHUNK])[:, 1])
            if progress:
                progress(min(start + CHUNK, len(X)) / len(X))
        raw_p = np.concatenate(parts)
        p = calibrate(cal, raw_p)
        loss = p * good["loan_amnt"].values * lgd
        decision = pd.Series("Review", index=good.index)
        decision[p <= approve_below] = "Approve"
        decision[p > decline_above] = "Decline"
        out.loc[ok, "Default risk (%)"] = (p * 100).round(1)
        out.loc[ok, "Expected loss ($)"] = loss.round(0)
        out.loc[ok, "Decision"] = decision.values
    return out


def score_batch(raw, params, model, cal, lgd, approve_below, decline_above):
    """Kept for older callers. Returns (results table, missing columns, rows with filled blanks, total requested)."""
    prep, missing_cols = prepare_batch(raw, params)
    if prep is None:
        return None, missing_cols, 0, 0.0
    out = score_prepared(raw, prep, params, model, cal, lgd, approve_below, decline_above)
    return out, [], prep["filled"], prep["requested"]


def run(profile, ctx):
    needed = ["models/lc_model.joblib", "models/lc_model_calibrated.joblib",
              "models/lc_prep_params.json", "data/clean/lc_test.csv"]
    return {"missing": [p for p in needed if not Path(p).exists()]}


def with_file_row(table):
    """Add the row number as it appears in the uploaded file (row 1 is the header)."""
    t = table.copy()
    t.insert(0, "File row", t.index + 2)
    return t


def render(result):
    st.subheader("Batch upload")
    if result["missing"]:
        st.error("Batch upload is not available right now.")
        return

    model, cal, params = load_assets()
    lgd = average_loss_fraction()

    st.write(
        "Upload a CSV of loan applications. Every row gets a default risk, an "
        "expected loss and a decision. Rows with problems are marked so you can fix them."
    )
    st.caption("Steps: 1 Upload, 2 Preview, 3 Check, 4 Assess, 5 Results, 6 Export.")

    # ---------- 1. Upload ----------
    st.markdown("#### 1. Upload")
    d1, d2 = st.columns(2)
    d1.download_button("Download a sample file", sample_file_bytes(),
                       "sample_applicants.csv", "text/csv")
    d2.download_button("Download a blank template", template_bytes(),
                       "applicants_template.csv", "text/csv")

    with st.expander("Which columns does my file need?"):
        st.write(
            "**Required:** loan_amnt, annual_inc, fico, purpose, home_ownership"
        )
        st.write(
            "**Optional:** dti, revol_util, open_acc, delinq_2yrs, emp_years. "
            "Blanks are filled with typical values."
        )
        extras = [c for c in EXTRA_NUM if c in params["num"]]
        if "verification_status" in params["cat"]:
            extras.append("verification_status (Verified, Source Verified or Not Verified)")
        if extras:
            st.write("**Also optional (more accurate if you have them):** " + ", ".join(extras))
        st.caption("The sample file includes a few deliberately bad rows so you can see how errors are shown.")

    st.markdown("**Your approval rules**")
    t1, t2 = st.columns(2)
    approve_below = t1.number_input("Approve if default risk is at most (%)",
                                    0.0, 100.0, 15.0, step=1.0, format="%.1f",
                                    key="lc_b_app") / 100.0
    decline_above = t2.number_input("Decline if default risk is above (%)",
                                    0.0, 100.0, 25.0, step=1.0, format="%.1f",
                                    key="lc_b_dec") / 100.0
    if decline_above < approve_below:
        st.error("The decline level must not be below the approve level.")
        return

    up = st.file_uploader("Upload applicants (CSV)", type=["csv"], key="lc_batch_file")
    if up is None:
        st.info("No file yet. Download the sample file above if you want to try it.")
        return

    try:
        raw = pd.read_csv(up)
    except Exception:
        st.error("This file could not be read as a CSV. Please check it and try again.")
        return
    if raw.empty:
        st.error("The file has no rows.")
        return
    if len(raw) > MAX_ROWS:
        st.warning(f"Only the first {MAX_ROWS:,} rows are used.")
        raw = raw.head(MAX_ROWS)

    # ---------- 2. Preview and column check ----------
    st.markdown("#### 2. Preview")
    st.caption(f"First 5 of {len(raw):,} rows.")
    st.dataframe(raw.head(5), width="stretch", hide_index=True)

    seen = {str(c).strip().lower() for c in raw.columns}
    known = set(REQUIRED + OPTIONAL + EXTRA_NUM + ["verification_status"])
    found_req = [c for c in REQUIRED if c in seen]
    miss_req = [c for c in REQUIRED if c not in seen]
    found_opt = [c for c in OPTIONAL + EXTRA_NUM + ["verification_status"] if c in seen]
    ignored = [c for c in raw.columns if str(c).strip().lower() not in known]
    st.markdown("**Column check** (names are matched ignoring capitals and spaces around them)")
    st.write("Required found: " + (", ".join(found_req) or "none"))
    if miss_req:
        st.error("Missing required columns: " + ", ".join(miss_req) + ". Rename or add them and upload again.")
        return
    st.write("Optional found: " + (", ".join(found_opt) or "none"))
    if ignored:
        st.caption("Not used (not part of the model): " + ", ".join(str(c) for c in ignored))

    # ---------- 3. Check rows ----------
    st.markdown("#### 3. Check")
    try:
        prep, _ = prepare_batch(raw, params)
    except Exception:
        st.error("This file could not be checked. Please check the columns and values.")
        return
    ok = prep["ok"]
    n_ok, n_bad = int(ok.sum()), int((~ok).sum())
    v1, v2 = st.columns(2)
    v1.metric("Valid rows", f"{n_ok:,}")
    v2.metric("Rows with problems", f"{n_bad:,}")
    if n_bad:
        bad = with_file_row(raw.loc[~ok])
        bad.insert(1, "Problem", prep["why"][~ok].values)
        with st.expander(f"See the {n_bad:,} rows with problems and why", expanded=n_bad <= 20):
            st.dataframe(bad, width="stretch", hide_index=True)
        st.download_button("Download rows with problems (CSV)", bad.to_csv(index=False).encode("utf-8"),
                           "batch_rows_with_problems.csv", "text/csv", key="lc_bad_dl")
        st.caption("These rows are skipped. They stay in the results marked 'Invalid row'.")
    if n_ok == 0:
        st.error("There are no valid rows to assess. Fix the problems above and upload again.")
        return
    if prep["filled"]:
        st.info(f"{prep['filled']} rows had blank optional values, filled with typical values.")

    # ---------- 4. Assess ----------
    st.markdown("#### 4. Assess")
    sig = (up.name, up.size, len(raw), round(approve_below, 4), round(decline_above, 4))
    stored = st.session_state.get("lc_batch_result")
    if not stored or stored["sig"] != sig:
        if stored:
            st.caption("The file or your rules changed since the last assessment. Run it again.")
        if st.button(f"Assess {n_ok:,} valid applications", key="lc_batch_run"):
            bar = st.progress(0.0, text="Assessing applications...")
            try:
                out = score_prepared(raw, prep, params, model, cal, lgd, approve_below, decline_above,
                                     progress=lambda f: bar.progress(f, text="Assessing applications..."))
            except Exception:
                bar.empty()
                st.error("This file could not be scored. Please check the columns and values.")
                return
            bar.empty()
            st.session_state["lc_batch_result"] = {"sig": sig, "out": out,
                                                   "requested": prep["requested"], "lgd": lgd}
            st.rerun()
        return
    out = stored["out"]
    requested = stored["requested"]
    st.success(f"Assessed {n_ok:,} applications.")

    # ---------- 5. Results ----------
    st.markdown("#### 5. Results")
    counts = out["Decision"].value_counts()
    valid = out[out["Decision"] != "Invalid row"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rows uploaded", f"{len(out):,}")
    m2.metric("Rows with problems", f"{int(counts.get('Invalid row', 0)):,}")
    m3.metric("Approve", f"{int(counts.get('Approve', 0)):,}")
    m4.metric("Review / Decline",
              f"{int(counts.get('Review', 0)):,} / {int(counts.get('Decline', 0)):,}")

    m5, m6 = st.columns(2)
    m5.metric("Total expected loss", f"${valid['Expected loss ($)'].sum():,.0f}")
    m6.metric("Total amount requested", f"${requested:,.0f}")

    show = st.multiselect("Show decisions", DECISIONS, default=DECISIONS, key="lc_batch_show")
    table = with_file_row(out)
    table = table[table["Decision"].isin(show)]
    if table.empty:
        st.info("No rows match the decisions you picked.")
    else:
        st.dataframe(table, width="stretch", hide_index=True)
        st.caption(f"Showing {len(table):,} of {len(out):,} rows.")

    # ---------- 6. Export ----------
    st.markdown("#### 6. Export")
    st.download_button("Download results (CSV)",
                       with_file_row(out).to_csv(index=False).encode("utf-8"),
                       "batch_results.csv", "text/csv")
    st.caption(
        f"Expected loss = chance of default x loan amount x the share usually lost "
        f"when a borrower defaults (about {lgd * 100:.0f}% on past loans). "
        "The file includes the skipped rows, marked 'Invalid row' with the reason. "
        "A person should review every Review and Decline."
    )