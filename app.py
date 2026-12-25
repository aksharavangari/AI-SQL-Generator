"""Streamlit SQL and Python generator. Generated code is displayed, never run.

This file is the Streamlit entry point and a backward-compatible façade:
the implementation lives in the `sqlgen` package (Phase 3 modular
architecture). Everything that existed before Phase 3 keeps working —
callers and tests import the public API from this module, including
`generate_code`, which routes through the app-level `genai` reference so
mocked-SDK tests keep patching `app.genai`.
"""

import os
import sys

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # pragma: no cover - AppTest sets __file__, be safe anyway
    _HERE = os.getcwd()
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import streamlit as st
from google import genai  # noqa: F401 - re-exported (tests patch app.genai)

from sqlgen import (  # noqa: F401 - re-exported for backward compatibility
    auth,
    config,
    db,
    examples,
    quota,
    store,
    validation,
)
from sqlgen import session as session_mod
from sqlgen.ai import GenerationError, build_prompt, clean_response  # noqa: F401
from sqlgen.ai.client import (
    DEFAULT_MODEL,  # noqa: F401
    _api_error_message,  # noqa: F401
    generate_code as _generate_code_impl,
)
from sqlgen.examples import (  # noqa: F401
    DIALECTS,
    EXAMPLES,
    HIGHLIGHT_LANGUAGE,
    SAMPLE_SCHEMAS,
)
from sqlgen.ui import components, shell, theme
from sqlgen.ui.pages import generator as generator_page

# ---------------------------------------------------------------------------
# Configuration (call-time environment reads).
# ---------------------------------------------------------------------------
_env_int = config._env_int  # noqa: SLF001 - compatibility alias
_env_flag = config._env_flag  # noqa: SLF001 - compatibility alias
session_timeout_seconds = config.session_timeout_seconds
login_max_attempts = config.login_max_attempts
login_lockout_seconds = config.login_lockout_seconds
registration_enabled = config.registration_enabled
registration_min_password_length = config.registration_min_password_length
generation_daily_limit = config.generation_daily_limit
generation_max_input_chars = config.generation_max_input_chars
schema_max_input_chars = config.schema_max_input_chars
code_max_input_chars = config.code_max_input_chars
gemini_timeout_seconds = config.gemini_timeout_seconds
default_theme = config.default_theme

# ---------------------------------------------------------------------------
# Database.
# ---------------------------------------------------------------------------
get_db = db.get_db
init_db = db.init_db
table_names = db.table_names

# ---------------------------------------------------------------------------
# Authentication.
# ---------------------------------------------------------------------------
ITERATIONS = auth.ITERATIONS
USERNAME_RE = auth.USERNAME_RE
hash_password = auth.hash_password
verify_password = auth.verify_password
_attempt_store = auth._attempt_store  # noqa: SLF001 - compatibility alias
login_lock_remaining = auth.login_lock_remaining
_record_login_failure = auth._record_login_failure  # noqa: SLF001 - alias
clear_login_failures = auth.clear_login_failures
reset_login_attempts = auth.reset_login_attempts
validate_registration = auth.validate_registration
register_user = auth.register_user
login_user = auth.login_user
get_all_users = auth.get_all_users

# ---------------------------------------------------------------------------
# Session and quota.
# ---------------------------------------------------------------------------
session_alive = session_mod.session_alive
_local_day = quota._local_day  # noqa: SLF001 - compatibility alias
generation_used_today = quota.generation_used_today
record_generation = quota.record_generation
release_generation = quota.release_generation
generation_remaining = quota.generation_remaining

# ---------------------------------------------------------------------------
# Gemini.
# ---------------------------------------------------------------------------


def generate_code(api_key, language, description, schema=None):
    """Backward-compatible entry point for code generation.

    Passes this module's `genai` reference so tests can keep patching
    `app.genai` with a fake SDK module.
    """
    return _generate_code_impl(api_key, language, description, schema=schema,
                               genai_module=genai)


# ---------------------------------------------------------------------------
# UI compatibility helpers.
# ---------------------------------------------------------------------------
_render_copy_button = components.render_copy_button  # noqa: SLF001 - alias


def show_login():
    shell.show_login()


def show_generator():
    generator_page.render(st.session_state.username)


# ---------------------------------------------------------------------------
# Entry point.
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="AI SQL & Python Query Generator",
        layout="wide",
        page_icon="🤖",
        initial_sidebar_state="auto",
    )
    # One centralized theme system applied before any page content renders.
    theme.apply_theme()
    init_db()
    logged_in = bool(st.session_state.get("logged_in"))
    if logged_in and not session_alive():
        logged_in = False
    if logged_in:
        shell.run()
    else:
        shell.show_login()


if __name__ == "__main__":
    main()
