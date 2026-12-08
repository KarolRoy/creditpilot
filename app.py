import json
import os
import sys
from pathlib import Path
import pandas as pd
import streamlit as st

# ---------- Gemini key: read from .streamlit/secrets.toml ----------
try:
    if "GEMINI_API_KEY" in st.secrets:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))   # so modules.chatbot_page can be found

from src.registry import BORROWER_MODULES, LENDER_MODULES
from src.modules import borrower_history
from src.logger import get_logger, audit, timed

log = get_logger("app")

st.set_page_config(
    page_title="CreditPilot",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- look ----------
from frontend import style

style.inject()   # loads frontend/theme.css (+ light/dark override from the toggle)

st.markdown(
    """
    <style>
    #MainMenu, footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- login ----------
from src.auth import login_gate, logout_button

user = login_gate()                  # stops here until the person is logged in
role = user["role"]
if not st.session_state.get("_login_logged"):      # log each login once, not on every rerun
    audit("login", user)
    st.session_state["_login_logged"] = True
if role != "admin":                  # borrower / lender are locked to their own mode
    st.session_state["mode"] = "Borrower" if role == "borrower" else "Lender"

FEATURES_FILE = Path(__file__).resolve().parent / "config" / "features_lc.json"
FLOAT_KEYS = ("dti", "revol_util")
HOME_LABELS = {"MORTGAGE": "Mortgage", "OWN": "Own", "RENT": "Rent"}
CHATBOT_PAGE = "Ask CreditPilot"
HOME_PAGE = "Home"          # menu name of the borrower start page (was "Your details")
STEP_TITLES = {1: "Financial profile", 2: "Credit profile", 3: "Loan details"}
STEP_INTRO = {
    1: "Tell us about your income and work. This is the starting point of the assessment.",
    2: "Your credit history. Hover over the ? next to a field if a term is unfamiliar.",
    3: "What you would like to borrow. The model compares the loan with your profile.",
}
HELP = {
    "annual_inc": "Your total income before tax, per year, in US dollars.",
    "emp": "How many years you have been in your current job.",
    "home": "Whether you rent, own with a mortgage, or own outright.",
    "fico": "Optional. A US-style credit score. Enter 0 if you do not know it - a typical value is used.",
    "open_acc": "How many credit accounts (cards, loans) you currently have open.",
    "delinq": "How many payments were 30 or more days late in the last 2 years.",
    "dti": "Debt-to-income: the share of your monthly income that goes to debt payments, in %.",
    "revol_util": "Card use: how much of your total credit card limit you are using, in %.",
    "loan_amnt": "How much you want to borrow, in US dollars.",
    "purpose": "What the loan is for. Different purposes carry different risk in the data.",
}


def load_features():
    with open(FEATURES_FILE) as f:
        return json.load(f)


def step_of(key):
    """Which guided step a field belongs to (by its name)."""
    k = key.lower()
    if "loan" in k or "purpose" in k:
        return 3
    if any(s in k for s in ("inc", "emp", "home")):
        return 1
    return 2


def help_for(f):
    if f.get("help"):
        return f["help"]
    key = f["key"].lower()
    for k, text in HELP.items():
        if k in key:
            return text
    return None


def active_steps(inputs):
    used = {step_of(f["key"]) for f in inputs}
    return [s for s in (1, 2, 3) if s in used]


def leave_history():
    """Picking a sidebar page or switching Borrower/Lender closes the History page."""
    st.session_state["show_history"] = False


# ---------- top bar: greeting | Borrower/Lender pills | theme switch + Menu ----------
with st.container(key="topbar"):
    t_greet, t_mode, t_right = st.columns([3, 1.7, 1.8], vertical_alignment="center")
    with t_greet:
        style.greeting(st.session_state.get("mode", "Borrower"))
    with t_mode:
        if role == "admin":
            mode = st.radio(
                "I am a:",
                ["Borrower", "Lender"],
                horizontal=True,
                key="mode",
                label_visibility="collapsed",
                on_change=leave_history,
            )
        else:
            mode = st.session_state["mode"]
            st.markdown(f'<span class="cp-tag">{mode} account</span>', unsafe_allow_html=True)
    with t_right:
        if mode == "Borrower":
            c_theme, c_menu = st.columns([1.6, 1], vertical_alignment="center")
            with c_theme:
                style.theme_toggle()
            with c_menu:
                # extra features live here, not in the sidebar. Add more buttons below the same way.
                with st.popover(":material/menu:", help="More features"):
                    st.caption("Features")
                    if st.button("History", key="menu_history", icon=":material/history:"):
                        st.session_state["show_history"] = True
        else:
            style.theme_toggle()

if mode == "Borrower":
    modules = [m for m in BORROWER_MODULES if m.ENABLED]
    pages = [HOME_PAGE] + [m.NAME for m in modules] + [CHATBOT_PAGE]
else:
    modules = [m for m in LENDER_MODULES if m.ENABLED]
    pages = [m.NAME for m in modules] + [CHATBOT_PAGE]

# ---------- sidebar: logo + menu ----------
nav_key = f"nav_{mode}"
goto = st.session_state.pop("_goto", None)      # set by the borrower form, the result page buttons and the lender queues
if goto:
    st.session_state["show_history"] = False    # any jump to a page closes the History page
if goto in pages:
    st.session_state[nav_key] = goto
elif nav_key in st.session_state and st.session_state[nav_key] not in pages:
    st.session_state.pop(nav_key)               # a page was renamed or switched off: fall back to the first one
with st.sidebar:
    # the same elements are drawn in both sidebar modes (theme.css hides the extras in the slim rail),
    # so Streamlit keeps the menu selection when the sidebar is collapsed / expanded
    style.nav_toggle()
    style.logo()
    st.markdown('<div class="cp-meta">Menu</div>', unsafe_allow_html=True)
    page = st.radio("Menu", pages, key=nav_key, label_visibility="collapsed",
                    format_func=style.nav_label, on_change=leave_history)
    st.markdown("---")
    if mode == "Borrower":
        st.caption(
            "US-style estimate, NOT a CIBIL score. Built on Lending Club data (USD). "
            "It shows how a typical lender using this model might decide."
        )
    else:
        st.caption("Estimates only. Flagged cases need human review.")
    st.markdown("---")
    st.caption(f"Signed in as {user['email']} ({role})")
    logout_button()


# ---------- helpers ----------
def run_modules(modules, profile, ctx):
    """Run every enabled module in order (later ones may use earlier results).
    A broken module is skipped, not fatal. Returns {module: result or error}."""
    out = {}
    for module in modules:
        try:
            result = module.run(profile, ctx)
            ctx["results"][module.__name__.split(".")[-1]] = result
            out[module.NAME] = ("ok", result)
        except Exception as e:
            log.exception("module %s failed", module.NAME)
            out[module.NAME] = ("error", e)
    return out


def show_selected(modules, outputs, selected):
    """Draw only the module chosen in the sidebar menu."""
    for module in modules:
        if module.NAME != selected:
            continue
        status, value = outputs.get(module.NAME, ("error", "not run"))
        if status == "error":
            st.error(f"The '{module.NAME}' section had a problem and was skipped. ({value})")
            return
        try:
            module.render(value)
        except Exception as e:
            st.error(f"The '{module.NAME}' section had a problem and was skipped. ({e})")


def borrower_outputs(profile):
    """Run the borrower modules once per profile and remember the answer for this session.
    Streamlit reruns the whole script on every click or slider move. Without this, each move on the
    Improve page would re-score the profile for every tab. The saved answer is dropped as soon as
    the profile changes, and a run that failed completely is never saved, so the user can retry."""
    sig = json.dumps(profile, sort_keys=True, default=str)
    cached = st.session_state.get("_bor_cache")
    if cached and cached[0] == sig:
        return cached[1]
    ctx = {"results": {}}                       # fresh holder for every run, so users never share data
    with st.spinner("Assessing your profile..."):
        with timed() as t:
            outputs = run_modules(modules, profile, ctx)
    audit("assessment_run", user, ms=t.ms,
          failed=[n for n, (s, _) in outputs.items() if s == "error"])
    if outputs and all(status == "error" for status, _ in outputs.values()):
        return outputs
    st.session_state["_bor_cache"] = (sig, outputs)
    status, score = outputs.get("Score", ("error", None))
    if status == "ok" and isinstance(score, dict):
        st.session_state["bf_summary"] = {k: score.get(k) for k in ("score", "band", "risk", "decision")}
        try:
            borrower_history.save(score)        # keep this real result for the History page (this session only)
        except Exception:
            pass                                # History must never break the assessment
    return outputs


# ---------- chatbot ----------
def chatbot_page():
    try:
        from modules.chatbot_page import render
    except Exception as e:
        st.error(f"The chatbot could not be loaded. ({e})")
        return
    render()


# ---------- borrower: guided assessment ----------
def nice(option):
    return HOME_LABELS.get(option, option.replace("_", " ").capitalize())


def _vals():
    return st.session_state.setdefault("bf_vals", {})


def draw_input(f, vals, sid):
    key = f"bf{sid}_{f['key']}"
    cur = vals.get(f["key"], f["default"])
    help_text = help_for(f)
    if f["type"] == "choice":
        opts = f["options"]
        idx = opts.index(cur) if cur in opts else opts.index(f["default"])
        return st.selectbox(f["label"], opts, index=idx, format_func=nice, key=key, help=help_text)
    if f["key"] in FLOAT_KEYS:
        return st.number_input(
            f["label"], min_value=float(f["min"]), max_value=float(f["max"]),
            value=float(cur), step=float(f["step"]), key=key, help=help_text,
        )
    optional = not f.get("required", True)
    return st.number_input(
        f["label"],
        min_value=0 if optional else int(f["min"]),
        max_value=int(f["max"]),
        value=int(cur),
        step=int(f["step"]),
        help=help_text,
        key=key,
    )


def validate(values, inputs):
    """Returns {field key: message}. Same rules as before, shown beside the field."""
    errs = {}
    for f in inputs:
        k = f["key"]
        if k not in values or f["type"] == "choice":
            continue
        v = values[k]
        if k == "loan_amnt" and v <= 0:
            errs[k] = "Loan amount must be above 0."
        elif k == "annual_inc" and v <= 0:
            errs[k] = "Yearly income must be above 0."
        elif k == "fico" and v != 0 and not f["min"] <= v <= f["max"]:
            errs[k] = (
                f"FICO score must be between {f['min']} and {f['max']} (or 0 if you do not know it). "
                "The model only knows borrowers in this range."
            )
    return errs


def start_assessment():
    steps = active_steps(load_features()["inputs"])
    st.session_state["bf_stage"] = steps[0]
    st.session_state.pop("bf_err", None)
    st.session_state["_goto"] = HOME_PAGE
    st.rerun()


def stepper(steps, pos):
    chips = []
    for i, sid in enumerate(steps):
        cls = "cp-chip good" if i < pos else ("cp-tag" if i == pos else "cp-chip")
        chips.append(f'<span class="{cls}">{i + 1}. {STEP_TITLES[sid]}</span>')
    st.markdown(
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:4px 0 10px 0">' + "".join(chips) + "</div>",
        unsafe_allow_html=True,
    )
    st.progress((pos + 1) / (len(steps) + 1))
    st.caption(f"Step {pos + 1} of {len(steps)}")


def borrower_home():
    style.page_header(
        "Understand your credit profile",
        "A private, plain-language estimate of your credit risk.",
        soft="before you apply.",
    )
    with style.card("home_how"):
        style.card_title("How it works", "Three short steps, about two minutes")
        c1, c2, c3 = st.columns(3)
        c1.markdown("**1. Enter your information**  \nIncome, credit history and the loan you want.")
        c2.markdown("**2. Get your estimate**  \nAn estimated score and default risk.")
        c3.markdown("**3. Understand the factors**  \nSee what influenced the result and test changes.")
    st.info(
        "This is a US-style estimate based on historical Lending Club loans (USD, 2013-2014). "
        "It is NOT a CIBIL score or an official FICO score, and it does not guarantee approval "
        "or rejection. The model has modest predictive power, so use it as guidance only."
    )
    has_result = bool(st.session_state.get("borrower_profile"))
    label = "Start a new assessment" if has_result else "Start credit assessment"
    if st.button(label, key="bf_start"):
        start_assessment()
    if has_result and modules:
        with style.card("home_prev"):
            style.card_title("Your latest assessment", "Saved only for this session")
            summary = st.session_state.get("bf_summary")
            if summary and summary.get("score") is not None:
                s1, s2, s3 = st.columns(3)
                s1.metric("CreditPilot score", summary["score"])
                s2.metric("Band", summary.get("band") or "-")
                if summary.get("risk") is not None:
                    s3.metric("Estimated default risk", f"{summary['risk'] * 100:.1f}%")
            else:
                st.write("You already completed an assessment in this session.")
            if st.button("View previous result", key="bf_prev"):
                st.session_state["_goto"] = modules[0].NAME
                st.rerun()


def step_form(sid, steps, inputs):
    pos = steps.index(sid)
    style.page_header(STEP_TITLES[sid], STEP_INTRO[sid])
    stepper(steps, pos)
    fields = [f for f in inputs if step_of(f["key"]) == sid]
    vals = _vals()
    errs = st.session_state.get("bf_err", {})
    last = pos == len(steps) - 1
    values = {}
    with st.form(f"bf_form_{sid}"):
        cols = st.columns(2)
        for i, f in enumerate(fields):
            with cols[i % 2]:
                values[f["key"]] = draw_input(f, vals, sid)
                if f["key"] in errs:
                    st.markdown(
                        f'<div style="color:var(--bad);font-size:0.85rem;margin:-6px 0 10px 0">{errs[f["key"]]}</div>',
                        unsafe_allow_html=True,
                    )
        b1, b2, _gap = st.columns([1, 1.3, 4])
        back = b1.form_submit_button("Back", key="bf_back")
        nxt = b2.form_submit_button("Review answers" if last else "Continue")
    helped = [f for f in fields if help_for(f)]
    if helped:
        with st.expander("What do these terms mean?"):
            for f in helped:
                st.markdown(f"**{f['label']}** - {help_for(f)}")
    if any(f["key"] == "fico" for f in fields):
        st.caption(
            "Why the limits? The model only learned from past US loans where borrowers had a FICO "
            "score of 660 or more, so it cannot judge scores outside the ranges shown."
        )
    if back or nxt:
        vals.update(values)                      # keep answers when moving between steps
        if nxt:
            e = validate(values, inputs)
            if e:
                st.session_state["bf_err"] = e
                st.rerun()
            st.session_state.pop("bf_err", None)
            st.session_state["bf_stage"] = steps[pos + 1] if not last else "review"
        else:
            st.session_state.pop("bf_err", None)
            st.session_state["bf_stage"] = steps[pos - 1] if pos > 0 else "home"
        st.session_state["_goto"] = HOME_PAGE
        st.rerun()


def _display(f, v):
    if f["type"] == "choice":
        return nice(v)
    if f["key"] == "fico" and v == 0:
        return "Not provided"
    return f"{v:,.0f}" if float(v) == int(v) else f"{v:g}"


def review_screen(steps, inputs):
    style.page_header("Review your answers", "Check everything, edit any section, then get your estimate.")
    vals = _vals()
    for f in inputs:
        vals.setdefault(f["key"], f["default"])
    for sid in steps:
        rows = [
            (f["label"], _display(f, vals[f["key"]]))
            for f in inputs if step_of(f["key"]) == sid
        ]
        # one clean card: title + Edit button on the first line, answers list below
        if style.review_card(str(sid), STEP_TITLES[sid], rows, edit_key=f"bf_edit_{sid}"):
            st.session_state["bf_stage"] = sid
            st.session_state["_goto"] = HOME_PAGE
            st.rerun()
    st.caption("Your answers are used only to calculate this estimate in your current session.")
    b1, b2, _gap = st.columns([1, 1.6, 4])
    if b1.button("Back", key="bf_back_rv"):
        st.session_state["bf_stage"] = steps[-1]
        st.session_state["_goto"] = HOME_PAGE
        st.rerun()
    if b2.button("Check my score", key="bf_submit", icon=":material/arrow_forward:"):
        errs = validate(vals, inputs)
        if errs:
            st.session_state["bf_err"] = errs
            first = min(step_of(k) for k in errs)
            st.session_state["bf_stage"] = first if first in steps else steps[0]
            st.session_state["_goto"] = HOME_PAGE
            st.rerun()
        profile = {}
        for f in inputs:
            v = vals[f["key"]]
            profile[f["key"]] = v if f["type"] == "choice" else float(v)
        if profile.get("fico") == 0:
            profile["fico"] = None                  # not known: a typical value is used
        st.session_state["borrower_profile"] = profile
        st.session_state["bf_stage"] = "home"
        if modules:
            st.session_state["_goto"] = modules[0].NAME   # jump to the score page
        st.rerun()


def borrower_details_form():
    inputs = load_features()["inputs"]
    steps = active_steps(inputs)
    stage = st.session_state.get("bf_stage", "home")
    if stage == "review":
        review_screen(steps, inputs)
    elif stage in steps:
        step_form(stage, steps, inputs)
    else:
        borrower_home()


def borrower_page():
    if page == HOME_PAGE:
        borrower_details_form()
        return
    profile = st.session_state.get("borrower_profile")
    if not profile:
        st.info("No assessment yet, so there is nothing to show here. Start your first assessment.")
        if st.button("Start credit assessment", key="bf_start_empty"):
            start_assessment()
        return
    outputs = borrower_outputs(profile)
    if outputs and all(status == "error" for status, _ in outputs.values()):
        st.error("We could not assess this profile right now. Please check your details and try again.")
        if st.button("Edit my details", key="bf_retry"):
            st.session_state["bf_stage"] = "review"
            st.session_state["_goto"] = HOME_PAGE
            st.rerun()
        return
    show_selected(modules, outputs, page)


def history_page():
    """Opened from the top-right Menu. Shows only assessments really run in this session."""
    profile = st.session_state.get("borrower_profile")
    if profile:
        borrower_outputs(profile)            # makes sure the latest assessment has been saved
    borrower_history.render(start_assessment)


# ---------- lender ----------
def lender_page():
    if not modules:
        st.info("No sections are switched on here yet.")
        return
    st.markdown(
        '<span class="cp-tag">Demo data</span> '
        '<span style="color:var(--muted);font-size:0.85rem">Historical Lending Club test records '
        "(US, USD, 2013-2014), not live customer applications.</span>",
        unsafe_allow_html=True,
    )
    ctx = {"results": {}}
    outputs = run_modules(modules, None, ctx)
    show_selected(modules, outputs, page)
    if page != "Applications":      # the Applications page has its own note
        st.caption("About this data: Lending Club loans (US, USD, 2013-2014). Estimates only.")


if mode == "Borrower" and st.session_state.get("show_history"):
    history_page()
elif page == CHATBOT_PAGE:
    chatbot_page()
elif mode == "Borrower":
    borrower_page()
else:
    lender_page()