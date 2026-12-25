"""Environment configuration.

Every value is read from the environment at call time so tests (and
operators) can change configuration without restarting the process, and so
no secret is ever hardcoded in source.
"""

import os


def _env_int(name, default, minimum=0):
    raw = os.environ.get(name, "").strip()
    try:
        value = int(raw) if raw else default
    except ValueError:
        return default
    return max(minimum, value)


def _env_flag(name, default=True):
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


def session_timeout_seconds():
    """Seconds of inactivity before the session is cleared. 0 disables it."""
    return _env_int("SESSION_TIMEOUT_SECONDS", 1800)


def login_max_attempts():
    return _env_int("LOGIN_MAX_ATTEMPTS", 5, 1)


def login_lockout_seconds():
    return _env_int("LOGIN_LOCKOUT_SECONDS", 300, 1)


def registration_enabled():
    return _env_flag("REGISTRATION_ENABLED", True)


def registration_min_password_length():
    return _env_int("REGISTRATION_MIN_PASSWORD_LENGTH", 8, 1)


def generation_daily_limit():
    """Successful generations allowed per user per local day. 0 = unlimited."""
    return _env_int("GENERATION_DAILY_LIMIT", 0)


def generation_max_input_chars():
    return _env_int("GENERATION_MAX_INPUT_CHARS", 4000, 1)


def schema_max_input_chars():
    """Maximum size of pasted CREATE TABLE schema input."""
    return _env_int("SCHEMA_MAX_INPUT_CHARS", 8000, 1)


def code_max_input_chars():
    """Maximum size of code submitted to explain/debug/optimize."""
    return _env_int("CODE_MAX_INPUT_CHARS", 8000, 1)


def gemini_timeout_seconds():
    return _env_int("GEMINI_TIMEOUT_SECONDS", 30, 1)


def default_theme():
    """Initial UI theme: 'light' or 'dark' (per-user choice overrides it)."""
    raw = os.environ.get("DEFAULT_THEME", "").strip().lower()
    return "dark" if raw == "dark" else "light"


def _read_streamlit_secrets_key():
    """Read GEMINI_API_KEY from .streamlit/secrets.toml without depending on Streamlit runtime."""
    try:
        import tomllib
        from pathlib import Path
        # Use CWD (Streamlit-compatible). This also keeps tests isolated when they chdir to tmp_path.
        p = Path.cwd() / ".streamlit" / "secrets.toml"
        if p.is_file():
            data = tomllib.loads(p.read_text(encoding="utf-8"))
            for name in ("GEMINI_API_KEY", "gemini_api_key"):
                value = data.get(name)
                if isinstance(value, str) and value.strip():
                    return value.strip()
    except Exception:
        pass
    return ""


def gemini_api_key():
    """Gemini API key from environment or Streamlit secrets (never logged)."""
    env = os.environ.get("GEMINI_API_KEY", "").strip()
    if env:
        return env
    # Direct file fallback (works for FastAPI/non-Streamlit processes too)
    file_key = _read_streamlit_secrets_key()
    if file_key:
        return file_key
    try:
        import streamlit as st  # lazy import; config may be used outside Streamlit
        secrets = st.secrets
        for name in ("GEMINI_API_KEY", "gemini_api_key"):
            try:
                value = secrets.get(name)
            except Exception:
                value = None
            if isinstance(value, str) and value.strip():
                return value.strip()
    except Exception:
        pass
    return ""
