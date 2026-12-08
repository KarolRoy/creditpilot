"""Look and feel for the whole app. Call inject() once at the top of app.py."""
import html as _html
from pathlib import Path
import pandas as pd
import streamlit as st

CSS_FILE = Path(__file__).resolve().parent / "theme.css"
GREEN = "#1B8A4E"
GREEN_DARK = "#146B3C"
GREEN_SOFT = "#DDEFE4"
AMBER = "#B7841A"
RED = "#D3402F"

# The light palette lives in theme.css (:root). Only dark needs an override.
DARK_OVERRIDE = """
:root{--bg:#121715;--bg-2:#0D110F;--sidebar-a:#171D1A;--sidebar-b:#171D1A;
--panel:#1C2421;--ink:#2FA866;--ink-hi:#F2F6F4;--on-ink:#06130C;--text:#D5DDD9;
--muted:#8FA098;--line:rgba(255,255,255,.08);--line-hi:rgba(255,255,255,.16);
--fill:rgba(255,255,255,.05);--grid:transparent;--tick:#2FA866;
--good:#5FD3A0;--bad:#FF7A6B;--warn:#E8B84A;
--accent-dark:#4BC283;--accent-soft:rgba(47,168,102,.18);
--shadow:0 1px 2px rgba(0,0,0,.25);
--shadow-hover:0 2px 4px rgba(0,0,0,.3),0 10px 28px rgba(0,0,0,.35);
--side-bg:#0F2A1F;--side-sel-bg:#E8F3EC;--side-sel-ink:#0F2A1F}
"""


def nav_open():
    """True = wide sidebar (icons + names), False = slim rail (icons only)."""
    return st.session_state.get("cp_nav_open", True)


def inject():
    """Load theme.css. Light is the default; the toggle switches to dark."""
    from frontend import chart_style

    chart_style.install()           # every chart call now gets the chart style
    css = CSS_FILE.read_text(encoding="utf-8")
    mode = st.session_state.get("cp_mode", "light")
    extra = DARK_OVERRIDE if mode == "dark" else ""
    side = f":root{{--side-w:{'272px' if nav_open() else '84px'}}}"
    st.markdown(f"<style>{css}{extra}{side}</style>", unsafe_allow_html=True)


def _set_mode():
    st.session_state["cp_mode"] = "light" if st.session_state["cp_light_toggle"] else "dark"


def theme_toggle():
    """Light mode switch. Call once (top bar or sidebar)."""
    st.toggle(
        "Light mode",
        key="cp_light_toggle",
        value=st.session_state.get("cp_mode", "light") == "light",
        on_change=_set_mode,
    )


def logo():
    """Brand mark. Only the badge when the sidebar is the slim icon rail."""
    cls = "cp-logo" if nav_open() else "cp-logo mini"
    st.markdown(f'<div class="{cls}">CreditPilot</div>', unsafe_allow_html=True)


def _toggle_nav():
    st.session_state["cp_nav_open"] = not nav_open()


def nav_toggle():
    """The « / » button at the top of the sidebar. Call inside `with st.sidebar:`."""
    icon = ":material/keyboard_double_arrow_left:" if nav_open() else ":material/keyboard_double_arrow_right:"
    st.button(icon, key="cp_nav_toggle", on_click=_toggle_nav, help="Collapse / expand the menu")


# Menu icons (Material Symbols). Add your own page names here; unknown pages get a grid icon.
NAV_ICONS = {
    "Home": "home",
    "Score": "speed",
    "Why this score": "insights",
    "Improve": "trending_up",
    "Scam checker": "shield",
    "Ask CreditPilot": "chat_bubble",
    "Applications": "description",
    "Applicant review": "person_search",
    "Batch upload": "upload_file",
    "Red flags": "flag",
    "Risk grades": "bar_chart",
    "Portfolio insights": "pie_chart",
}


def nav_label(page_name):
    """Label for one menu entry: icon + name. The label never changes (so the menu keeps its selection);
    in the slim rail theme.css simply hides the name and leaves the icon."""
    return f":material/{NAV_ICONS.get(page_name, 'grid_view')}:  {page_name}"


def nav_profile():
    """Round avatar pinned to the bottom of the sidebar."""
    st.markdown('<div class="cp-side-avatar">CP</div>', unsafe_allow_html=True)


def greeting(who):
    """'Good morning, Borrower!' in the serif display font, like the reference."""
    from datetime import datetime
    try:
        from zoneinfo import ZoneInfo
        hour = datetime.now(ZoneInfo("Asia/Kolkata")).hour
    except Exception:
        hour = datetime.now().hour
    part = "morning" if hour < 12 else ("afternoon" if hour < 17 else "evening")
    st.markdown(f'<div class="cp-greet">Good {part}, {_html.escape(who)}!</div>', unsafe_allow_html=True)


def avatar(initials="CP"):
    st.markdown(f'<div class="cp-avatar">{_html.escape(initials)}</div>', unsafe_allow_html=True)


def page_header(title, subtitle="", soft=""):
    """Big page title. `soft` is shown after the title in a lighter colour,
    like 'Welcome Back,  Sujon' in the reference."""
    soft_html = f' <span class="cp-soft">{_html.escape(soft)}</span>' if soft else ""
    sub = f'<div class="cp-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="cp-header"><div class="cp-title">{title}{soft_html}</div>{sub}</div>',
        unsafe_allow_html=True,
    )


def band(text):
    st.markdown(f'<div class="cp-band">{text}</div>', unsafe_allow_html=True)


def card(name):
    """White rounded card around any widgets/charts. `name` must be unique on the page.
        with style.card("factors"):
            style.card_title("Score factors", "What moves your score")
            show(fig)
    """
    return st.container(key=f"card_{name}")


def card_title(title, subtitle=""):
    sub = f'<div class="cp-cs">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="cp-ct">{title}</div>{sub}', unsafe_allow_html=True)


def hero(label, value, sub=""):
    """Green highlight card."""
    sub_html = f'<div class="cp-hero-label">{sub}</div>' if sub else ""
    st.markdown(
        f'<div class="cp-hero"><div class="cp-hero-label">{label}</div>'
        f'<div class="cp-big">{value}</div>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def credit_card(amount, label="Credit Card", brand="VISA", number="**** 909090", exp="EXP 09/26"):
    """The green VISA card from the reference."""
    st.markdown(
        f'<div class="cp-credit"><div class="top"><span>{_html.escape(brand)}</span><span>)))</span></div>'
        f'<div class="lbl">{_html.escape(label)}</div><div class="amt">{amount}</div>'
        f'<div class="foot"><span>{_html.escape(number)}</span><span>{_html.escape(exp)}</span></div></div>',
        unsafe_allow_html=True,
    )


def stat(label, value, sub="", pill=""):
    """Small stat: label, big value, optional green pill (e.g. '+2.8%')."""
    pill_html = f'<span class="cp-tag">{_html.escape(pill)}</span>' if pill else ""
    sub_html = f'<div class="cp-stat-l">{sub}</div>' if sub else ""
    st.markdown(
        f'<div class="cp-stat"><div class="cp-stat-l">{label}</div>'
        f'<div class="cp-stat-row"><div class="cp-stat-v">{value}</div>{pill_html}</div>{sub_html}</div>',
        unsafe_allow_html=True,
    )


# ---------- pill table ----------
_CHIP = {
    "low": "good", "approve": "good", "approved": "good", "successful": "good",
    "paid": "good", "good": "good", "yes": "good", "active": "good",
    "medium": "warn", "review": "warn", "warning": "warn", "fair": "warn",
    "high": "bad", "decline": "bad", "declined": "bad", "failed": "bad",
    "rejected": "bad", "poor": "bad",
    "pending": "", "new": "", "draft": "",
}


def _cell(v, col, money, pct, chip_cols):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if col in money:
        try:
            return f"${float(v):,.0f}"
        except (TypeError, ValueError):
            pass
    if col in pct:
        try:
            return f"{float(v):.1f}%"
        except (TypeError, ValueError):
            pass
    text = _html.escape(str(v))
    if col in chip_cols:
        cls = _CHIP.get(str(v).strip().lower(), "")
        return f'<span class="cp-chip {cls}"><i></i>{text}</span>'
    return text


def table(df, money_cols=(), pct_cols=(), chip_cols=None, max_height=520):
    """Soft pill table (replaces st.dataframe for display).
    money_cols -> formatted as $12,345      pct_cols -> formatted as 12.3%
    chip_cols  -> coloured pill (auto-detected for Low/Medium/High/Approve/... columns)
    """
    money, pct = set(money_cols), set(pct_cols)
    cols = [str(c) for c in df.columns]
    df = df.copy()
    df.columns = cols
    if chip_cols is None:
        chip_cols = [
            c for c in cols
            if df[c].astype(str).str.strip().str.lower().isin(_CHIP.keys()).all() and len(df) > 0
        ]
    chip = set(chip_cols)

    def is_num(c):
        return c in money or c in pct or pd.api.types.is_numeric_dtype(df[c])

    head = "".join(
        f'<th class="{"num" if is_num(c) else ""}">{_html.escape(c)}</th>' for c in cols
    )
    rows = []
    for _, r in df.iterrows():
        tds = "".join(
            f'<td class="{"num" if is_num(c) else ""}">{_cell(r[c], c, money, pct, chip)}</td>'
            for c in cols
        )
        rows.append(f"<tr>{tds}</tr>")
    st.markdown(
        f'<div class="cp-tablewrap" style="max-height:{int(max_height)}px">'
        f'<table class="cp-table"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>',
        unsafe_allow_html=True,
    )


def chart_card(name, title, value="", pill="", sub="", right="", fig=None, height=None):
    """The reference chart card: small title (+ right label), big serif value, green pill, then the chart.

        style.chart_card("trend", "Total listing", "$50,500.00", pill="+12%", sub="compared to last month",
                         right="Year to Date", fig=fig)
    """
    from frontend import chart_style
    with card(name):
        pill_html = f'<span class="cp-tag">{_html.escape(pill)}</span>' if pill else ""
        sub_html = f'<span class="cp-cs" style="margin:0">{_html.escape(sub)}</span>' if sub else ""
        right_html = f'<span class="cp-cs" style="margin:0">{_html.escape(right)}</span>' if right else ""
        value_html = f'<div class="cp-kpi-v">{_html.escape(str(value))}</div>' if value != "" else ""
        st.markdown(
            f'<div class="cp-cc-top"><span class="cp-ct">{_html.escape(title)}</span>{right_html}</div>'
            f'{value_html}<div class="cp-cc-row">{pill_html}{sub_html}</div>',
            unsafe_allow_html=True,
        )
        if fig is not None:
            st.plotly_chart(chart_style.style_fig(fig, height=height or 230))


# ---------- review page pieces ----------
def kv_table(rows):
    """Clean two-column answers list. rows = [(label, value), ...]"""
    def esc(x):
        return _html.escape(str(x)).replace("$", "&#36;")   # stop Streamlit reading $ as math

    body = "".join(
        f'<tr><td class="k">{esc(k)}</td><td class="v">{esc(v)}</td></tr>' for k, v in rows
    )
    st.markdown(f'<table class="cp-kv"><tbody>{body}</tbody></table>', unsafe_allow_html=True)


def review_card(name, title, rows, edit_key=None):
    """Review card: title on the left, Edit button on the right, answers below.
    Returns True when Edit is clicked. `name` must be unique on the page."""
    with card(f"review_{name}"):
        left, right = st.columns([6, 1], vertical_alignment="center")
        with left:
            st.markdown(f'<div class="cp-rv-title">{_html.escape(title)}</div>', unsafe_allow_html=True)
        with right:
            clicked = st.button(
                "Edit", key=edit_key or f"edit_{name}", icon=":material/edit:", width="stretch"
            )
        kv_table(rows)
    return clicked