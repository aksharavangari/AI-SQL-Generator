"""AI operations tests: prompt builders, client, operations."""

import json
import pytest

from sqlgen.ai import (
    prompts,
    client,
    operations,
    DEFAULT_MODEL,
    GenerationError,
)


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def test_build_prompt_backward_compatible():
    out = prompts.build_prompt("SQL", "find top 5")
    assert out.startswith("Write SQL code for the following request.")
    assert "without Markdown fences" in out
    assert out.endswith("find top 5")


def test_build_generate_prompt_without_schema():
    out = prompts.build_generate_prompt("Python", "sort list")
    assert "Write Python code" in out


def test_build_generate_prompt_with_schema():
    out = prompts.build_generate_prompt("SQL", "list users", schema="CREATE TABLE users (id INT);")
    assert "Database schema:" in out
    assert "CREATE TABLE users" in out
    assert "list users" in out


def test_build_explain_prompt_beginner():
    out = prompts.build_explain_prompt("SELECT 1;", "SQL", style="beginner")
    assert "beginner-friendly" in out
    assert "Explain the following SQL code" in out


def test_build_explain_prompt_technical():
    out = prompts.build_explain_prompt("SELECT 1;", "Python", style="technical")
    assert "technical reference" in out


def test_build_correct_prompt_with_error():
    out = prompts.build_correct_prompt("SELECT * FORM t;", "SQL", "syntax error at FORM")
    assert "SELECT * FORM t;" in out
    assert "syntax error at FORM" in out
    assert "Corrections" in out


def test_build_correct_prompt_with_schema():
    out = prompts.build_correct_prompt("bad", "SQL", schema="CREATE TABLE t (x INT);")
    assert "Only use tables and columns" in out
    assert "CREATE TABLE t" in out


def test_build_optimize_prompt_sections():
    out = prompts.build_optimize_prompt("SELECT * FROM t", "SQL")
    for section in ("Potential issues", "Suggested indexes", "Improvements", "Assumptions"):
        assert section in out


# ---------------------------------------------------------------------------
# Client: mocked SDK tests (backward compatibility)
# ---------------------------------------------------------------------------

def _fake_sdk_module(captured, text="  SELECT 1;\n", error=None):
    """Mirror the test helper from test_generation.py."""
    from unittest.mock import MagicMock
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
    class FakeModule:
        Client = FakeClient
    return FakeModule()


def test_client_call_model_passes_timeout(monkeypatch):
    monkeypatch.setenv("GEMINI_TIMEOUT_SECONDS", "13")
    captured = {}
    fake = _fake_sdk_module(captured)
    out = client.call_model("KEY", "prompt", genai_module=fake)
    assert out == "SELECT 1;"
    assert captured["http_options"].timeout == 13_000


def test_client_call_model_uses_base_url(monkeypatch):
    monkeypatch.setenv("GEMINI_BASE_URL", "http://localhost:1234/")
    captured = {}
    fake = _fake_sdk_module(captured)
    client.call_model("KEY", "prompt", genai_module=fake)
    assert captured["http_options"].base_url == "http://localhost:1234/"


def test_client_call_model_model_override(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "custom-model")
    captured = {}
    fake = _fake_sdk_module(captured)
    client.call_model("KEY", "prompt", genai_module=fake)
    assert captured["model"] == "custom-model"


def test_client_generate_code_calls_build_generate_prompt():
    captured = {}
    fake = _fake_sdk_module(captured)
    out = client.generate_code("KEY", "SQL", "desc", schema=None, genai_module=fake)
    assert out == "SELECT 1;"
    assert "Write SQL code" in captured["contents"]


# ---------------------------------------------------------------------------
# Error mapping
# ---------------------------------------------------------------------------

from google.genai import errors as genai_errors

@pytest.mark.parametrize("code,needle", [
    (400, "400"), (401, "GEMINI_API_KEY"), (403, "GEMINI_API_KEY"),
    (404, "not available"), (429, "quota"), (503, "unavailable"),
])
def test_api_error_messages(code, needle):
    err = genai_errors.APIError(code, {"error": {"message": "boom"}})
    with pytest.raises(GenerationError) as exc:
        client.call_model("SECRET", "prompt", genai_module=_fake_sdk_module({}, error=err))
    msg = str(exc.value)
    assert needle.lower() in msg.lower()
    assert "SECRET" not in msg


def test_timeout_maps_to_clear_message():
    import httpx
    with pytest.raises(GenerationError) as exc:
        client.call_model("KEY", "p", genai_module=_fake_sdk_module({}, error=httpx.ReadTimeout("boom")))
    assert "did not respond within" in str(exc.value)


def test_unexpected_exception_maps_to_safe_message():
    with pytest.raises(GenerationError) as exc:
        client.call_model("SECRET", "p", genai_module=_fake_sdk_module({}, error=ValueError("bad SECRET")))
    assert "SECRET" not in str(exc.value)
    assert "GEMINI_API_KEY" in str(exc.value)


# ---------------------------------------------------------------------------
# Operations (explain, correct, optimize) - mocked SDK
# ---------------------------------------------------------------------------

def test_explain_code_invokes_client(monkeypatch):
    captured = {}
    fake = _fake_sdk_module(captured, text="This explains the code.")
    out = operations.explain_code("KEY", "code", "SQL", style="beginner", genai_module=fake)
    assert out == "This explains the code."
    assert "beginner-friendly" in captured["contents"]


def test_correct_code_invokes_client(monkeypatch):
    captured = {}
    fake = _fake_sdk_module(captured, text="Fixed code.\n\nCorrections: fixed X.")
    out = operations.correct_code("KEY", "bad", "SQL", error_message="err", genai_module=fake)
    assert "Fixed code" in out
    assert "Corrections" in out


def test_optimize_code_invokes_client(monkeypatch):
    captured = {}
    fake = _fake_sdk_module(captured, text="Potential issues: ...\nAssumptions: ...")
    out = operations.optimize_code("KEY", "code", "SQL", genai_module=fake)
    assert "Potential issues" in out
    assert "Assumptions" in out


# ---------------------------------------------------------------------------
# Local mock server round-trip (shared fixture from conftest)
# ---------------------------------------------------------------------------

def test_real_sdk_roundtrip_explain(app, local_gemini):
    local_gemini["text"] = "Explanation of the query."
    out = operations.explain_code("local-test-key", "SELECT 1;", "SQL")
    assert out == "Explanation of the query."
    assert local_gemini["requests"]


def test_real_sdk_roundtrip_correct(app, local_gemini):
    local_gemini["text"] = "SELECT 1;\n\nCorrections: fixed X."
    out = operations.correct_code("local-test-key", "bad", "SQL")
    assert "Corrections" in out


def test_real_sdk_roundtrip_optimize(app, local_gemini):
    local_gemini["text"] = "Potential issues: ...\nAssumptions: ..."
    out = operations.optimize_code("local-test-key", "code", "SQL")
    assert "Assumptions" in out
