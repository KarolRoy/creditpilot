"""CreditPilot logging.

1. get_logger(name)  -> normal Python logger writing to logs/creditpilot.log (rotating, 1 MB x 5)
2. audit(event, ...) -> one row in the Supabase `audit_log` table (who did what, when).

Both are best-effort: a logging problem must NEVER break the app.
Do not pass sensitive inputs (income, FICO, names) in `details`: IDs, outcomes, counts, timings only.
"""
import logging
import os
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
_FMT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
_configured = False


def _setup():
    global _configured
    if _configured:
        return
    LOG_DIR.mkdir(exist_ok=True)
    root = logging.getLogger("creditpilot")
    root.setLevel(logging.INFO)
    root.propagate = False
    if not root.handlers:                       # Streamlit reruns the script: don't add handlers twice
        fh = RotatingFileHandler(LOG_DIR / "creditpilot.log", maxBytes=1_000_000,
                                 backupCount=5, encoding="utf-8")
        fh.setFormatter(logging.Formatter(_FMT))
        root.addHandler(fh)
    _configured = True


def get_logger(name: str = "app") -> logging.Logger:
    _setup()
    return logging.getLogger(f"creditpilot.{name}")


# ---------- audit trail in Supabase ----------
_client = None


def _secret(name):
    val = os.environ.get(name)
    if val:
        return val
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


def _supabase():
    global _client
    if _client is None:
        url, key = _secret("SUPABASE_URL"), _secret("SUPABASE_KEY")
        if not url or not key:
            return None
        from supabase import create_client
        _client = create_client(url, key)
    return _client


def audit(event: str, user: dict | None = None, target: str | None = None, **details):
    """Record an event. Always writes to the log file; also to Supabase when configured."""
    log = get_logger("audit")
    email = (user or {}).get("email")
    role = (user or {}).get("role")
    log.info("event=%s user=%s role=%s target=%s details=%s", event, email, role, target, details)
    try:
        sb = _supabase()
        if sb is not None:
            sb.table("audit_log").insert({
                "event": event, "user_email": email, "role": role,
                "target": target, "details": details or None,
            }).execute()
    except Exception as e:                      # never break the app because logging failed
        log.warning("audit write to Supabase failed: %s", e)


class timed:
    """with timed() as t: ...work...   then t.ms gives milliseconds."""
    def __enter__(self):
        self._t = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.ms = round((time.perf_counter() - self._t) * 1000)
        return False