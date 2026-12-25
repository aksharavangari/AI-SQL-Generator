"""AI SQL & Python Generator — application package.

Layout (Phase 3 modular architecture):

    sqlgen.config      environment configuration (read at call time)
    sqlgen.db          SQLite schema, migrations, connection helpers
    sqlgen.auth        password hashing, registration, login, rate limiting
    sqlgen.session     inactivity timeout for logged-in sessions
    sqlgen.quota       per-user daily generation limits
    sqlgen.validation  input validation, schema parsing, mismatch detection
    sqlgen.examples    example prompts and sample schemas
    sqlgen.store       history, favourites, user settings, dashboard stats
    sqlgen.ai          prompt builders, Gemini client, AI operations
    sqlgen.ui          theme, shared components and the page router

app.py remains the Streamlit entry point and re-exports the public API so
existing callers and tests keep working unchanged.
"""

__version__ = "2.0.0"
