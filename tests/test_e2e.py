"""End-to-end browser tests (Playwright + real Streamlit server).

Marked `e2e` and deselected by default (see pytest.ini). Run with:

    pytest -m e2e tests/test_e2e.py

No external network and no paid API calls: the app is pointed at a local
mock Gemini HTTP server via GEMINI_BASE_URL. Requires a Chromium binary
(auto-detected, otherwise skipped).
"""

import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[1]
# Portable default (overridable); never a machine-specific absolute path.
SHOTS = Path(os.environ.get("E2E_SCREENSHOT_DIR")
             or Path(tempfile.gettempdir()) / "ai-sql-generator-e2e")
ADMIN_PASSWORD = "E2e-Admin-Pass!9"

# Exactly what the local mock Gemini endpoint returns (stripped by the app).
MOCK_OUTPUT = (
    "SELECT TOP 5 c.name, SUM(o.total) AS spend\n"
    "FROM customers c JOIN orders o ON o.cid = c.id\n"
    "GROUP BY c.name ORDER BY spend DESC;"
)

CHROMIUM_CANDIDATES = [
    os.environ.get("CHROMIUM_PATH"),
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
]


def _find_chromium():
    for path in CHROMIUM_CANDIDATES:
        if path and Path(path).exists():
            return path
    return None


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---------- local mock Gemini server ----------

@pytest.fixture(scope="module")
def mock_gemini():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - http.server API
            length = int(self.headers.get("Content-Length", 0))
            self.rfile.read(length)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            body = {
                "candidates": [{
                    "content": {
                        "parts": [{"text": MOCK_OUTPUT}],
                        "role": "model",
                    },
                    "finishReason": "STOP",
                }]
            }
            import json as _json
            self.wfile.write(_json.dumps(body).encode())

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()


# ---------- live Streamlit server ----------

def _start_app(tmp_path_factory, mock_url, extra_env=None, name="app"):
    port = _free_port()
    cwd = tmp_path_factory.mktemp(f"e2e-{name}-cwd")
    env = os.environ.copy()
    env.pop("GEMINI_API_KEY", None)
    env.update({
        "GEMINI_API_KEY": "e2e-fake-key",
        "GEMINI_BASE_URL": mock_url,
        "APP_ADMIN_PASSWORD": ADMIN_PASSWORD,
        "LOGIN_MAX_ATTEMPTS": "2",
        "LOGIN_LOCKOUT_SECONDS": "120",
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
    })
    env.update(extra_env or {})
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run",
         str(REPO_ROOT / "app.py"),
         "--server.port", str(port),
         "--server.headless", "true",
         "--browser.gatherUsageStats", "false"],
        cwd=str(cwd),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    import urllib.request
    deadline = time.time() + 45
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base + "/_stcore/health", timeout=2) as r:
                if r.status == 200:
                    return proc, base
        except Exception:  # noqa: BLE001 - server not up yet
            time.sleep(0.4)
    proc.terminate()
    raise RuntimeError(f"streamlit server on port {port} never became healthy")


@pytest.fixture(scope="module")
def app_server(tmp_path_factory, mock_gemini):
    proc, base = _start_app(tmp_path_factory, mock_gemini)
    yield base
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


@pytest.fixture(scope="module")
def timeout_server(tmp_path_factory, mock_gemini):
    """Server with a 5-second session inactivity timeout."""
    proc, base = _start_app(
        tmp_path_factory, mock_gemini,
        extra_env={"SESSION_TIMEOUT_SECONDS": "5"}, name="timeout",
    )
    yield base
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


@pytest.fixture(scope="module")
def browser():
    chromium = _find_chromium()
    if not chromium:
        pytest.skip("no Chromium/Chrome binary found; set CHROMIUM_PATH")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        yield pw.chromium.launch(
            executable_path=chromium,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )


@pytest.fixture()
def page(browser, app_server):
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    context.grant_permissions(["clipboard-read", "clipboard-write"],
                              origin=app_server)
    pg = context.new_page()
    yield pg
    context.close()


def _shot(page, name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / name), full_page=True)


def _login(page, base, username, password):
    # If on registration view, switch to sign-in
    if page.locator("text=Set up your workspace account").first.is_visible():
        try:
            page.get_by_role("button", name="Back to sign in", exact=True).click(timeout=2000)
            page.wait_for_selector("text=Welcome back", timeout=10000)
        except Exception:
            pass
    page.get_by_label("Username", exact=True).fill(username)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Sign in", exact=True).click()


def _register(page, username, password):
    page.get_by_role("button", name="Create an account", exact=True).click()
    page.wait_for_selector("text=Set up your workspace account", timeout=10000)
    page.get_by_label("Username", exact=True).fill(username)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Create Account", exact=True).click()


# ---------- the desktop journey ----------

def test_desktop_journey(page, app_server):
    base = app_server

    # 1. Login page renders.
    page.goto(base)
    page.wait_for_selector("text=Welcome back")
    assert page.get_by_text("Welcome back").is_visible()
    _shot(page, "01-login-page.png")

    # 2. Register a new user.
    _register(page, "e2e_user", "Password123")
    page.wait_for_selector("text=Account created")
    _shot(page, "02-registration-success.png")

    # 3. Log in.
    _login(page, base, "e2e_user", "Password123")
    page.wait_for_selector("text=Code Generator")
    page.wait_for_selector("textarea")  # generator fully rendered
    _shot(page, "03-logged-in.png")

    # 4. Example button fills the prompt.
    page.get_by_role("button", name="Top customers by spend").click()
    page.wait_for_function(
        "() => (document.querySelector('textarea')?.value || '')"
        ".startsWith('Find the top 5 customers')"
    )
    _shot(page, "04-example-filled.png")

    # 5. Generate code through the mock endpoint.
    page.get_by_role("button", name="Generate Code").click()
    page.wait_for_selector("#genai-copy-btn", timeout=30000)
    page.wait_for_selector("code", timeout=15000)
    page.wait_for_selector("code")
    code_text = page.locator("code").first.inner_text()
    assert "SELECT TOP 5" in code_text
    _shot(page, "05-generated-output.png")

    # 6. Copy button puts the exact code on the clipboard.
    page.locator("#genai-copy-btn").click()
    page.wait_for_function(
        "() => document.getElementById('genai-copy-btn')"
        ".textContent.includes('Copied')",
        timeout=10000,
    )
    clip = page.evaluate("navigator.clipboard.readText()")
    assert clip.strip() == MOCK_OUTPUT  # exact generated code, no extras

    # 7. Download button yields generated.sql with the same content.
    with page.expect_download() as dl_info:
        page.get_by_role("button", name="⬇️ Download .sql").click()
    download = dl_info.value
    assert download.suggested_filename == "generated.sql"
    saved = SHOTS / "generated.sql"
    download.save_as(str(saved))
    assert saved.read_text().strip() == MOCK_OUTPUT

    # 8. Empty input is rejected before any API call.
    page.locator("textarea").first.fill("")
    page.get_by_role("button", name="Generate Code").click()
    page.wait_for_selector("text=Please describe what you want")
    _shot(page, "06-empty-input-warning.png")

    # 9. Output survives a rerun (changing dialect re-runs the script).
    page.get_by_role("button", name="Top customers by spend").click()
    page.locator('[data-testid="stSelectbox"]').first.click()
    page.get_by_role("option", name="Python").click()
    page.wait_for_selector("text=Generated code")
    page.wait_for_selector("#genai-copy-btn")
    assert "SELECT TOP 5" in page.locator("code").first.inner_text()
    _shot(page, "07-output-survives-rerun.png")

    # 10. Logout returns to the login screen.
    page.get_by_role("button", name="Logout").click()
    page.wait_for_selector("text=Welcome back")
    _shot(page, "08-after-logout.png")

    # 11. Admin panel with the env password.
    _login(page, base, "admin", ADMIN_PASSWORD)
    page.wait_for_selector("text=Admin Panel")
    page.get_by_role("button", name="View Registered Users").click()
    page.wait_for_selector("text=Registered Users")
    # Streamlit draws dataframe cells onto a canvas, so the row text is not
    # readable from the DOM (content assertions live in tests/test_ui.py,
    # which reads the widget proto directly); here we verify the table
    # element actually renders in the real browser.
    page.wait_for_selector('[data-testid="stDataFrame"]', timeout=15000)
    page.wait_for_selector('[data-testid="data-grid-canvas"]', timeout=15000)
    assert page.locator('[data-testid="stDataFrame"]').count() == 1
    _shot(page, "09-admin-panel.png")
    page.get_by_role("button", name="Logout").click()
    page.wait_for_selector("text=Welcome back")

    # 12. Rate limiting locks after 2 failed attempts (server config).
    _login(page, base, "ghost_user", "wrong-one")
    page.wait_for_selector("text=Invalid username or password")
    _login(page, base, "ghost_user", "wrong-two")
    page.wait_for_selector("text=Invalid username or password")
    _login(page, base, "ghost_user", "Password123")  # correct pw, still locked
    page.wait_for_selector("text=Too many failed attempts")
    _shot(page, "10-login-lockout.png")


def test_session_inactivity_timeout(timeout_server, page):
    base = timeout_server
    page.goto(base)
    page.wait_for_selector("text=Welcome back")
    _register(page, "timeout_user", "Password123")
    page.wait_for_selector("text=Account created")
    _login(page, base, "timeout_user", "Password123")
    page.wait_for_selector("text=Code Generator")

    # Idle past SESSION_TIMEOUT_SECONDS=5, then trigger a rerun by
    # changing the dialect select box.
    time.sleep(6.5)
    page.locator('[data-testid="stSelectbox"]').first.click()
    page.get_by_role("option", name="Python").click()
    page.wait_for_selector("text=session expired due to inactivity")
    page.wait_for_selector("text=Welcome back")
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / "11-session-expired.png"), full_page=True)


def test_mobile_viewport(app_server, browser):
    context = browser.new_context(viewport={"width": 390, "height": 844},
                                  is_mobile=True, has_touch=True)
    context.grant_permissions(["clipboard-read", "clipboard-write"],
                              origin=app_server)
    page = context.new_page()
    try:
        page.goto(app_server)
        page.wait_for_selector("text=Welcome back")
        _shot(page, "12-mobile-login.png")
        _register(page, "mobile_user", "Password123")
        page.wait_for_selector("text=Account created")
        _login(page, app_server, "mobile_user", "Password123")
        page.wait_for_selector("text=Code Generator")
        page.wait_for_selector("textarea")  # generator fully rendered
        page.get_by_role("button", name="Top customers by spend").click()
        page.wait_for_function(
            "() => (document.querySelector('textarea')?.value || '')"
            ".startsWith('Find the top 5 customers')"
        )
        page.get_by_role("button", name="Generate Code").click()
        page.wait_for_selector("#genai-copy-btn", timeout=30000)
        page.wait_for_selector("code", timeout=15000)
        _shot(page, "13-mobile-generated.png")
        # The copy button must remain reachable on a narrow viewport.
        assert page.locator("#genai-copy-btn").is_visible()
    finally:
        context.close()
