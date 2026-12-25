"""LIVE Gemini API tests — opt-in only, may incur cost.

Skipped unless BOTH are set at pytest invocation:
  RUN_API_TESTS=1
  GEMINI_API_KEY=<real key>

Run manually:
  RUN_API_TESTS=1 GEMINI_API_KEY=... pytest -m api tests/test_api_live.py

The key is captured at module import (collection time), BEFORE conftest's
autouse `clean_env` fixture strips it from os.environ for each test.
"""

import os

import pytest

# Captured at collection time, while the real environment is intact.
_API_KEY = os.environ.get("GEMINI_API_KEY", "")


def _live_enabled() -> bool:
    return os.environ.get("RUN_API_TESTS") == "1" and bool(_API_KEY)


pytestmark = [
    pytest.mark.api,
    pytest.mark.skipif(
        not _live_enabled(),
        reason="live API tests require RUN_API_TESTS=1 and GEMINI_API_KEY",
    ),
]


def test_live_generation_sql(app):
    out = app.generate_code(_API_KEY, "SQL",
                            "List the 5 most recent orders with total amount")
    assert out, "live API returned empty output"
    assert "SELECT" in out.upper()


def test_live_generation_invalid_key_fails_cleanly(app):
    with pytest.raises(app.GenerationError) as excinfo:
        app.generate_code("INVALID-KEY-FOR-TEST", "SQL", "desc")
    msg = str(excinfo.value)
    assert "INVALID-KEY-FOR-TEST" not in msg  # never echo the key back
    assert msg  # a user-safe message, not a raw traceback
