"""Gemini API tests — MOCKED by default (no network, no cost).

The only test that touches the network is marked `api` and requires
RUN_API_TESTS=1 plus GEMINI_API_KEY (see tests/test_api_live.py).
"""

import json
import time
from unittest.mock import MagicMock, patch

import httpx
import pytest
from google.genai import errors as genai_errors


# ---------- prompt construction and model selection (mocked client) ----------

def _fake_client(captured, text="  SELECT 1;\n", error=None):
    class FakeClient:
        def __init__(self, api_key=None, http_options=None):
            captured["api_key"] = api_key
            captured["http_options"] = http_options

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        @property
        def models(self):
            m = MagicMock()
            if error is not None:
                m.generate_content.side_effect = error
            else:
                m.generate_content.side_effect = lambda model, contents: (
                    captured.update(model=model, contents=contents)
                    or MagicMock(text=text)
                )
            return m

    return FakeClient


def test_generate_code_mocked_prompt_and_model(app, monkeypatch):
    captured = {}
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client(captured)
        out = app.generate_code("FAKE-KEY", "SQL", "find top 5 customers")
    assert out == "SELECT 1;"  # stripped
    assert captured["model"] == "gemini-3.5-flash-lite"  # documented default
    assert captured["api_key"] == "FAKE-KEY"
    p = captured["contents"]
    assert p.startswith("Write SQL code for the following request.")
    assert "without Markdown fences" in p
    assert p.endswith("find top 5 customers")


def test_generate_code_env_model_override(app, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom-test")
    captured = {}
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client(captured, text="x")
        app.generate_code("FAKE-KEY", "Python", "sort a list")
    assert captured["model"] == "gemini-custom-test"


def test_generate_code_passes_timeout_to_sdk(app, monkeypatch):
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "17")
    captured = {}
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client(captured)
        app.generate_code("FAKE-KEY", "SQL", "desc")
    opts = captured["http_options"]
    assert opts.timeout == 17_000  # HttpOptions.timeout is milliseconds


def test_generate_code_empty_response_text(app):
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client({}, text=None)
        assert app.generate_code("FAKE-KEY", "SQL", "desc") == ""


# ---------- error mapping (mocked SDK errors) ----------

@pytest.mark.parametrize(
    ("code", "needle"),
    [
        (400, "400"),
        (401, "GEMINI_API_KEY"),
        (403, "GEMINI_API_KEY"),
        (404, "not available"),
        (429, "quota"),
        (503, "unavailable"),
    ],
)
def test_api_error_messages_are_specific(app, code, needle):
    err = genai_errors.APIError(code, {"error": {"message": "boom"}})
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client({}, error=err)
        with pytest.raises(app.GenerationError) as excinfo:
            app.generate_code("SECRET-KEY-DO-NOT-LEAK", "SQL", "desc")
    msg = str(excinfo.value)
    assert needle.lower() in msg.lower()
    assert "SECRET-KEY-DO-NOT-LEAK" not in msg  # never leak the key
    assert "boom" not in msg  # never leak upstream internals


def test_timeout_maps_to_clear_message(app):
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client({}, error=httpx.ReadTimeout("timed out"))
        with pytest.raises(app.GenerationError) as excinfo:
            app.generate_code("SECRET-KEY", "SQL", "desc")
    assert "did not respond within" in str(excinfo.value)
    assert "GEMINI_TIMEOUT_SECONDS" in str(excinfo.value)


def test_unexpected_exception_maps_to_safe_message(app):
    with patch.object(app, "genai") as fake_genai:
        fake_genai.Client = _fake_client({}, error=ValueError("bad key format SECRET"))
        with pytest.raises(app.GenerationError) as excinfo:
            app.generate_code("SECRET-KEY", "SQL", "desc")
    msg = str(excinfo.value)
    assert "Check your connection and GEMINI_API_KEY" in msg
    assert "SECRET" not in msg


# ---------- local mock server round-trip (still no external network) ----------
# The `local_gemini` fixture (local HTTP server + GEMINI_BASE_URL override)
# lives in conftest.py and is shared with the AppTest quota tests.


def test_real_sdk_roundtrip_against_local_mock(app, local_gemini):
    """Exercises the real google-genai client + our code path, offline."""
    out = app.generate_code("local-test-key", "SQL", "find top 5 customers")
    assert out == "SELECT 1;"
    assert local_gemini["requests"], "SDK never called the endpoint"
    req = local_gemini["requests"][0]
    assert "generateContent" in req["path"]
    # SDK serializes contents as a parts list; stringify for the check.
    assert "find top 5 customers" in json.dumps(req["prompt"])


def test_sdk_timeout_against_slow_local_mock(app, local_gemini, monkeypatch):
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "1")
    local_gemini["delay"] = 3
    start = time.time()
    with pytest.raises(app.GenerationError) as excinfo:
        app.generate_code("local-test-key", "SQL", "desc")
    elapsed = time.time() - start
    assert "did not respond within 1 seconds" in str(excinfo.value)
    assert elapsed < 10  # bounded by our timeout, not the 3 s server delay


def test_sdk_http_error_against_local_mock(app, local_gemini):
    local_gemini["status"] = 429
    with pytest.raises(app.GenerationError) as excinfo:
        app.generate_code("local-test-key", "SQL", "desc")
    assert "quota" in str(excinfo.value).lower()
