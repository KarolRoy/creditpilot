import time

import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client

DEBUG = False  # set True to show a small debug line on the login screen
MAX_AGE = 60 * 60 * 24 * 30  # keep the login for 30 days

LOGIN_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&display=swap');

/* the whole login screen becomes one centred white card */
[data-testid="stMainBlockContainer"], .block-container {
    max-width: 480px !important;
    margin: 6vh auto 0 auto !important;
    padding: 2.6rem 2.4rem 2rem 2.4rem !important;
    background: #ffffff;
    border-radius: 24px;
    box-shadow: 0 10px 40px rgba(31, 90, 61, 0.10);
}
[data-testid="stSidebar"] { display: none; }

.cp-brand {
    display: inline-block;
    background: #1f5a3d;
    color: #ffffff;
    font-weight: 700;
    letter-spacing: 0.2em;
    font-size: 0.78rem;
    padding: 9px 18px;
    border-radius: 12px;
    margin-bottom: 1.4rem;
}
.cp-title {
    font-family: 'Playfair Display', serif;
    font-weight: 700;
    font-size: 2.2rem;
    line-height: 1.15;
    color: #1b1f1c;
}
.cp-title span { color: #8a928c; font-weight: 600; }
.cp-sub { color: #6b736d; margin: 0.5rem 0 1.4rem 0; font-size: 0.95rem; }
.cp-note { color: #8a928c; font-size: 0.78rem; text-align: center; margin-top: 1.2rem; }

/* inputs: soft grey-green so they show up on the white card */
div[data-baseweb="input"] {
    background: #f3f6f3 !important;
    border: 1px solid #d9e1db !important;
    border-radius: 12px !important;
}
div[data-baseweb="base-input"] { background: transparent !important; }
div[data-baseweb="input"]:focus-within { border-color: #1f5a3d !important; }

/* buttons */
.stButton > button {
    background: #1f5a3d;
    color: #ffffff;
    border: none;
    border-radius: 12px;
    padding: 0.6rem 1.2rem;
    font-weight: 600;
}
.stButton > button:hover { background: #17482f; color: #ffffff; }
</style>
"""


def _client():
    # one client PER browser session (never share a logged-in client between users)
    if "sb" not in st.session_state:
        st.session_state.sb = create_client(
            st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
        )
    return st.session_state.sb


def _load_role(user_id: str) -> str:
    row = (_client().table("app_user").select("role")
           .eq("user_id", user_id).single().execute())
    return row.data["role"]


def _js(code: str):
    components.html(f"<script>{code}</script>", height=0)


def _save_tokens(session):
    _js(
        f'document.cookie="sb_access={session.access_token}; path=/; max-age={MAX_AGE}; SameSite=Lax";'
        f'document.cookie="sb_refresh={session.refresh_token}; path=/; max-age={MAX_AGE}; SameSite=Lax";'
    )


def _clear_tokens():
    _js(
        'document.cookie="sb_access=; path=/; max-age=0";'
        'document.cookie="sb_refresh=; path=/; max-age=0";'
    )


def _stay_fresh():
    """Back button fix: if the browser shows an old saved copy of the page,
    reload it so the login is restored from the cookie (or the login page shows
    after logout)."""
    _js(
        "const w = window.parent;"
        "if (!w.__cpPageshow) {"
        "  w.__cpPageshow = true;"
        "  w.addEventListener('pageshow', function(e){ if (e.persisted) { w.location.reload(); } });"
        "}"
    )


def _restore():
    """Log the user back in from the browser cookies (refresh / back button)."""
    cookies = st.context.cookies
    access = cookies.get("sb_access")
    refresh = cookies.get("sb_refresh")

    if DEBUG:
        st.session_state["_dbg"] = f"cookies seen: {list(cookies.keys())}"

    # just logged out: never auto-login from leftover cookies
    if st.session_state.get("_logged_out"):
        if access or refresh:
            _clear_tokens()
        else:
            st.session_state.pop("_logged_out", None)
        return None

    if not (access and refresh):
        return None
    try:
        res = _client().auth.set_session(access, refresh)
        _save_tokens(res.session)  # tokens rotate, so save the new ones
        return {"email": res.user.email, "role": _load_role(res.user.id)}
    except Exception as e:
        if DEBUG:
            st.session_state["_dbg"] = f"restore failed: {e}"
        _clear_tokens()
        return None


def login_gate() -> dict:
    """Show login/sign-up until the user is signed in. Returns {'email','role'}."""
    _stay_fresh()

    if "user" in st.session_state:
        return st.session_state.user

    user = _restore()
    if user:
        st.session_state.user = user
        return user

    page = st.empty()
    with page.container():
        st.markdown(LOGIN_CSS, unsafe_allow_html=True)
        st.markdown('<div class="cp-brand">CREDITPILOT</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="cp-title">Understand your credit profile '
            '<span>before you apply.</span></div>'
            '<div class="cp-sub">Log in to your private credit estimate.</div>',
            unsafe_allow_html=True,
        )
        if DEBUG:
            st.caption(st.session_state.get("_dbg", "no debug yet"))

        tab_in, tab_up = st.tabs(["Log in", "Sign up"])

        with tab_in:
            email = st.text_input("Email", key="li_email", placeholder="you@example.com")
            pw = st.text_input("Password", type="password", key="li_pw",
                               placeholder="Your password")
            clicked = st.button("Log in", width="stretch")

        with tab_up:
            email2 = st.text_input("Email", key="su_email", placeholder="you@example.com")
            pw2 = st.text_input("Password", type="password", key="su_pw",
                                placeholder="At least 6 characters")
            role = st.radio("I am a", ["borrower", "lender"], horizontal=True,
                            key="su_role", format_func=str.title)
            if st.button("Create account", width="stretch"):
                try:
                    _client().auth.sign_up({
                        "email": email2.strip(), "password": pw2,
                        "options": {"data": {"role": role}},
                    })
                    st.success("Account created. Now log in "
                               "(check your email first if confirmation is on).")
                except Exception as e:
                    st.error(f"Could not sign up: {e}")

        st.markdown(
            '<div class="cp-note">US-style estimate, not a CIBIL score. Guidance only.</div>',
            unsafe_allow_html=True,
        )

    if clicked:
        try:
            res = _client().auth.sign_in_with_password(
                {"email": email.strip(), "password": pw})
            user = {"email": res.user.email, "role": _load_role(res.user.id)}
        except Exception as e:
            st.error(f"Log in failed: {e}")
        else:
            _save_tokens(res.session)
            st.session_state.user = user
            page.empty()  # hide the login screen (no rerun, so the cookie gets saved)
            return user

    st.stop()  # nothing below this runs until logged in


def logout_button():
    if st.sidebar.button("Log out"):
        try:
            _client().auth.sign_out()
        except Exception:
            pass
        _clear_tokens()
        time.sleep(1)  # let the browser delete the cookies before we rerun
        st.session_state.clear()
        st.session_state["_logged_out"] = True
        st.rerun()