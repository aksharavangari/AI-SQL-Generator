"""Shared fixtures: isolated per-test databases, sanitized env, fresh caches."""

import importlib.util
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = REPO_ROOT / "app.py"

# Every environment variable the app reads. Removed before each test so a
# developer's shell can never leak into results; tests opt back in explicitly.
CONFIG_ENV_VARS = [
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "GEMINI_BASE_URL",
    "GEMINI_TIMEOUT_SECONDS",
    "APP_ADMIN_PASSWORD",
    "LOGIN_MAX_ATTEMPTS",
    "LOGIN_LOCKOUT_SECONDS",
    "SESSION_TIMEOUT_SECONDS",
    "REGISTRATION_ENABLED",
    "REGISTRATION_MIN_PASSWORD_LENGTH",
    "GENERATION_DAILY_LIMIT",
    "GENERATION_MAX_INPUT_CHARS",
    "RUN_API_TESTS",
]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in CONFIG_ENV_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture(autouse=True)
def isolated_workdir(tmp_path, monkeypatch):
    """Run every test in its own directory so users.db is created there."""
    monkeypatch.chdir(tmp_path)


@pytest.fixture(autouse=True)
def fresh_streamlit_state():
    """Drop cached resources and session state so tests cannot see each other."""
    st.cache_resource.clear()
    try:
        st.session_state.clear()
    except Exception:  # noqa: BLE001 - bare-mode clear is best effort
        pass
    yield
    st.cache_resource.clear()
    try:
        st.session_state.clear()
    except Exception:  # noqa: BLE001
        pass


@pytest.fixture(scope="session")
def app_module():
    """Import app.py once per session (config is read at call time)."""
    spec = importlib.util.spec_from_file_location("app_under_test", APP_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["app_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def app(app_module, isolated_workdir):
    """app module with a freshly initialized database in the test directory."""
    app_module.init_db()
    return app_module


@pytest.fixture()
def app_path():
    return str(APP_PATH)


@pytest.fixture()
def local_gemini(app, monkeypatch):
    """A local HTTP server speaking the generateContent contract.

    Sets GEMINI_BASE_URL + GEMINI_API_KEY so the REAL google-genai client
    round-trips against 127.0.0.1 — no external network, no cost.
    Tests tune `state` (text/status/delay) before triggering a generation.
    """

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - http.server API
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            payload = json.loads(body or b"{}")
            state["requests"].append(
                {"path": self.path, "prompt": payload.get("contents", "")}
            )
            if state["delay"]:
                time.sleep(state["delay"])
            self.send_response(state["status"])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            if state["status"] == 200:
                resp = json.dumps(
                    {"candidates": [{"content": {"parts": [
                        {"text": state["text"]}], "role": "model"},
                        "finishReason": "STOP"}]}
                ).encode()
                self.wfile.write(resp)
            else:
                self.wfile.write(json.dumps(
                    {"error": {"message": "mocked failure"}}).encode())

        def log_message(self, *a):
            pass

    state = {"text": "SELECT 1;", "status": 200, "delay": 0, "requests": []}
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    monkeypatch.setenv("GEMINI_BASE_URL", base)
    monkeypatch.setenv("GEMINI_API_KEY", "local-test-key")
    yield state
    server.shutdown()
    server.server_close()
