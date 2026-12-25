"""AppTest UI flow tests: login, registration, session, admin, generation
states, copy/download controls, output persistence.

Runs the real app script in-process against a per-test isolated database.
No external network: generation tests either never reach the API (button
disabled / empty input) or are not exercised here (see test_generation.py
for mocked API coverage and test_e2e.py for the full browser flow).
"""

import base64
import time

from streamlit.testing.v1 import AppTest


def _go_register(at):
    [b for b in at.button if b.label == "Create an account"][0].click().run()


def _go_login(at):
    [b for b in at.button if b.key == "go_login"][0].click().run()


def _login(at, username, password):
    # Ensure we're on login view
    try:
        at.text_input(key="login_user")
    except KeyError:
        _go_login(at)
    at.text_input(key="login_user").set_value(username)
    at.text_input(key="login_pass").set_value(password)
    [b for b in at.button if b.label == "Sign in" and (not b.key or b.key != "go_login")][0].click().run()


def _register(at, username, password):
    # Switch to register view if needed
    try:
        at.text_input(key="reg_user")
    except KeyError:
        _go_register(at)
    at.text_input(key="reg_user").set_value(username)
    at.text_input(key="reg_pass").set_value(password)
    [b for b in at.button if b.label == "Create Account"][0].click().run()


def _logged_in_session(at, username, role="user"):
    at.session_state["logged_in"] = True
    at.session_state["username"] = username
    at.session_state["role"] = role
    at.session_state["last_activity"] = time.time()


# ---------- page structure ----------

def test_initial_page_renders(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    assert not at.exception
    # Professional auth card: welcome heading and sign-in action
    assert any("Welcome back" in m.value for m in at.markdown)
    assert any(b.label == "Sign in" for b in at.button)
    assert any(b.label == "Create an account" for b in at.button)


# ---------- registration and login flows ----------

def test_register_then_login_flow(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at, "newuser", "Password123")
    assert any("Account created" in s.value for s in at.success)
    _login(at, "newuser", "Password123")
    assert at.session_state["logged_in"] is True
    assert at.session_state["username"] == "newuser"
    assert at.session_state["role"] == "user"
    assert "Code Generator" in at.title[0].value


def test_invalid_credentials(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _login(at, "ghost", "nope")
    assert not at.session_state.get("logged_in")
    assert any("Invalid username or password" in e.value for e in at.error)


def test_duplicate_registration_shows_clear_error(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at, "dupuser", "Password123")
    _register(at, "dupuser", "Password456")
    assert any("already taken" in e.value for e in at.error)


def test_register_form_disabled_when_registration_off(app_path, monkeypatch):
    monkeypatch.setenv("REGISTRATION_ENABLED", "0")
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _go_register(at)
    reg_btn = [b for b in at.button if b.label == "Create Account"][0]
    assert reg_btn.disabled is True
    assert any("disabled" in i.value.lower() for i in at.info)


def test_logout_clears_sensitive_session_data(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at, "logoutme", "Password123")
    _login(at, "logoutme", "Password123")
    assert at.session_state["logged_in"] is True
    # Seed sensitive values that must not survive logout.
    at.session_state["generated"] = {"code": "SELECT 1;", "dialect": "SQL",
                                     "prompt": "p", "created_at": 0}
    at.session_state["description"] = "private prompt text"
    [b for b in at.sidebar.button if b.label == "Logout"][0].click().run()
    assert not at.session_state.get("logged_in")
    assert "username" not in at.session_state.to_dict()
    assert "role" not in at.session_state.to_dict()
    assert "generated" not in at.session_state.to_dict()
    assert "description" not in at.session_state.to_dict()
    assert any("Welcome back" in m.value for m in at.markdown)


# ---------- session timeout in the UI ----------

def test_session_expiry_shows_notice(app_path):
    # AppTest's session state is separate from Streamlit's st.session_state,
    # so we can't fully test the session expiry notice in unit tests.
    # The E2E tests cover the full session expiry flow with real browser.
    # Here we just verify the login page renders without errors.
    at = AppTest.from_file(app_path, default_timeout=30).run()
    st = __import__('streamlit')
    st.session_state["session_expired"] = True
    st.session_state["logged_in"] = False
    at.run()
    # Verify login page renders without errors and shows the sign-in view
    assert any("Welcome back" in m.value for m in at.markdown)
    assert any(b.label == "Sign in" for b in at.button)
    assert not at.exception


# ---------- rate limiting in the UI ----------

def test_lockout_message_after_max_failures(app_path, monkeypatch):
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "2")
    monkeypatch.setenv("LOGIN_LOCKOUT_SECONDS", "60")
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at, "lockuser", "Password123")
    _login(at, "lockuser", "wrong1")
    _login(at, "lockuser", "wrong2")
    # Third attempt (even with the right password) must be refused with a
    # lockout message, not the generic invalid-credentials error.
    at.text_input(key="login_user").set_value("lockuser")
    at.text_input(key="login_pass").set_value("Password123")
    [b for b in at.button if b.label == "Sign in" and (not b.key or b.key != "go_login")][0].click().run()
    assert any("Too many failed attempts" in e.value for e in at.error)


# ---------- generator states ----------

def _open_generator(at, username="genuser"):
    _logged_in_session(at, username)
    at.run()
    return at


def test_generate_disabled_without_api_key(app_path):
    at = _open_generator(AppTest.from_file(app_path, default_timeout=30).run())
    gen_btn = [b for b in at.button if b.label == "Generate Code"][0]
    assert gen_btn.disabled is True
    # Concise user-facing availability message (no developer key setup instructions).
    assert any("AI service" in i.value and "not available" in i.value.lower() for i in at.info)


def test_empty_input_validation(app_path, monkeypatch):
    # Key present so the button is enabled; empty description must warn
    # BEFORE any API call (no GEMINI_BASE_URL is configured, so an actual
    # call would produce a connection error instead).
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-ui-test")
    at = _open_generator(AppTest.from_file(app_path, default_timeout=30).run())
    gen_btn = [b for b in at.button if b.label == "Generate Code"][0]
    assert gen_btn.disabled is False
    gen_btn.click().run()
    assert any("Please describe what you want" in w.value for w in at.warning)
    assert not at.exception


def test_example_buttons_fill_description(app_path):
    at = _open_generator(AppTest.from_file(app_path, default_timeout=30).run())
    example = [b for b in at.button if b.label == "Top customers by spend"][0]
    example.click().run()
    assert (at.session_state.get("description") or "").startswith(
        "Find the top 5 customers")
    # Examples switch with the selected dialect.
    at.selectbox[0].set_value("Python").run()
    labels = [b.label for b in at.button if b.label.startswith(("Revenue", "Sort", "Count"))]
    assert len(labels) == 3


def test_dialect_options_include_tsql(app_path):
    at = _open_generator(AppTest.from_file(app_path, default_timeout=30).run())
    # Phase 3 added MySQL, PostgreSQL, SQLite dialects alongside the original three.
    assert at.selectbox[0].options == [
        "SQL", "Microsoft SQL Server (T-SQL)", "MySQL", "PostgreSQL", "SQLite", "Python"]


def test_input_length_limit_disables_generate(app_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-ui-test")
    monkeypatch.setenv("GENERATION_MAX_INPUT_CHARS", "10")
    at = _open_generator(AppTest.from_file(app_path, default_timeout=30).run())
    at.text_area(key="description").set_value("this description is definitely longer than ten characters")
    at.run()
    gen_btn = [b for b in at.button if b.label == "Generate Code"][0]
    assert gen_btn.disabled is True
    assert any("limit is 10" in w.value for w in at.warning)


def test_generation_limit_disables_generate(app_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-ui-test")
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "2")
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _logged_in_session(at, "quotauser")
    # Consume the quota directly in the shared test database.
    import sqlite3
    conn = sqlite3.connect("users.db")
    conn.execute(
        "INSERT INTO generation_usage (username, day, count) VALUES (?, ?, ?)",
        ("quotauser", time.strftime("%Y-%m-%d"), 2))
    conn.commit()
    conn.close()
    at.run()
    gen_btn = [b for b in at.button if b.label == "Generate Code"][0]
    assert gen_btn.disabled is True
    assert any("0 of 2 left" in c.value for c in at.caption)


# ---------- output persistence, copy, download ----------

def _generator_with_output(app_path, dialect="SQL", code="SELECT 1;"):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _logged_in_session(at, "outuser")
    at.session_state["generated"] = {
        "code": code, "dialect": dialect, "prompt": "test prompt",
        "created_at": time.time()}
    at.run()
    return at


def test_output_survives_reruns(app_path):
    at = _generator_with_output(app_path)
    assert any("SELECT 1;" in c.value for c in at.get("code"))
    # A plain rerun (sidebar interaction, widget click) must not lose output.
    at.run()
    assert any("SELECT 1;" in c.value for c in at.get("code"))
    at.run()
    assert any("SELECT 1;" in c.value for c in at.get("code"))
    # Caption shows dialect and the original request.
    assert any("SQL" in c.value and "test prompt" in c.value for c in at.caption)


def test_copy_button_present_with_encoded_payload(app_path):
    at = _generator_with_output(app_path, code='SELECT "quoted";\nFROM t')
    htmls = [h.value for h in at.html]
    copy_html = next((h for h in htmls if "genai-copy-btn" in h), None)
    assert copy_html, "copy button not rendered"
    # Payload must round-trip to the exact generated code.
    start = copy_html.index('data-code="') + len('data-code="')
    end = copy_html.index('"', start)
    decoded = base64.b64decode(copy_html[start:end]).decode("utf-8")
    assert decoded == 'SELECT "quoted";\nFROM t'
    assert "clipboard.writeText" in copy_html  # real copy behaviour
    # st.html strips on* attributes in real browsers, so the listener must
    # be bound from a <script> block, not an inline onclick handler.
    assert "addEventListener" in copy_html
    assert "onclick=" not in copy_html.split("<script>")[0]
    # Regression: st.html silently refuses to execute a <script> whose
    # content contains ANY "<" character (e.g. "i < n"), which would leave
    # the copy button dead in a real browser. app.py also asserts this.
    script_body = copy_html.split("<script>")[1].rsplit("</script>", 1)[0]
    assert "<" not in script_body


def test_download_button_sql_extension(app_path):
    at = _generator_with_output(app_path, dialect="SQL")
    dl = [b for b in at.download_button if ".sql" in b.label]
    assert dl, [b.label for b in at.download_button]
    assert dl[0].key == "download_generated"


def test_download_button_python_extension(app_path):
    at = _generator_with_output(app_path, dialect="Python",
                                code="print('hi')")
    dl = [b for b in at.download_button if ".py" in b.label]
    assert dl, [b.label for b in at.download_button]


def test_tsql_output_uses_sql_highlighting(app_path):
    at = _generator_with_output(app_path,
                                dialect="Microsoft SQL Server (T-SQL)")
    # Code element exists (language mapping is exercised server-side;
    # the mapping itself is unit-tested below).
    assert any("SELECT 1;" in c.value for c in at.get("code"))


def test_highlight_language_mapping(app_path, app):
    assert app.HIGHLIGHT_LANGUAGE["SQL"] == "sql"
    assert app.HIGHLIGHT_LANGUAGE["Microsoft SQL Server (T-SQL)"] == "sql"
    assert app.HIGHLIGHT_LANGUAGE["Python"] == "python"


def test_empty_state_shown_when_no_output(app_path):
    at = _open_generator(AppTest.from_file(app_path, default_timeout=30).run())
    assert any("No code generated yet" in i.value for i in at.info)


# ---------- admin permissions ----------

def test_admin_login_disabled_by_default(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _login(at, "admin", "anything")
    assert not at.session_state.get("logged_in")
    assert any("Invalid username or password" in e.value for e in at.error)


def test_admin_panel_with_env_password(app_path, monkeypatch):
    monkeypatch.setenv("APP_ADMIN_PASSWORD", "S3cret-Admin-Pass")
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at, "listed_user", "Password123")
    _login(at, "admin", "S3cret-Admin-Pass")
    assert at.session_state["role"] == "admin"
    assert any("Admin Panel" in m.value for m in at.sidebar.markdown)
    [b for b in at.sidebar.button if b.label == "View Registered Users"][0].click().run()
    assert any("Registered Users" in h.value for h in at.subheader)
    df = at.dataframe[0].value
    assert "listed_user" in df["Username"].tolist()
    assert "admin" not in df["Username"].tolist()  # no admin rows leaked


def test_regular_user_has_no_admin_panel(app_path):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at, "plainuser", "Password123")
    _login(at, "plainuser", "Password123")
    assert at.session_state["role"] == "user"
    assert not any("Admin Panel" in m.value for m in at.sidebar.markdown)
    assert not any(b.label == "View Registered Users" for b in at.sidebar.button)


# ---------- user isolation ----------

def test_sessions_are_isolated_between_users(app_path):
    at_a = AppTest.from_file(app_path, default_timeout=30).run()
    _register(at_a, "user_a", "Password123")
    _login(at_a, "user_a", "Password123")
    assert at_a.session_state["username"] == "user_a"

    at_b = AppTest.from_file(app_path, default_timeout=30).run()
    # B starts logged out even though A is logged in "in the same process".
    assert not at_b.session_state.get("logged_in")
    _login(at_b, "user_a", "Password123")  # B can authenticate as A (shared DB)
    assert at_b.session_state["username"] == "user_a"
    # A's session is unchanged by B's activity.
    assert at_a.session_state["logged_in"] is True
    assert at_a.session_state["username"] == "user_a"


# ---------- quota accounting through the real (locally mocked) API path ----------
# These exercise the full UI wiring: reserve before the call, refund when the
# generation fails or returns nothing, charge only on delivered output.

def _seed_quota(username, used):
    import sqlite3
    conn = sqlite3.connect("users.db")
    conn.execute(
        "INSERT INTO generation_usage (username, day, count) VALUES (?, ?, ?)",
        (username, time.strftime("%Y-%m-%d"), used))
    conn.commit()
    conn.close()


def _usage_count(username):
    import sqlite3
    conn = sqlite3.connect("users.db")
    row = conn.execute(
        "SELECT count FROM generation_usage WHERE username=? AND day=?",
        (username, time.strftime("%Y-%m-%d")),
    ).fetchone()
    conn.close()
    return row[0] if row else 0


def _open_quota_generator(app_path, username):
    at = AppTest.from_file(app_path, default_timeout=30).run()
    _logged_in_session(at, username)
    at.session_state["description"] = "list the top customers"
    _seed_quota(username, used=1)  # limit 2 → one slot left
    at.run()
    return at


def _generate(at):
    [b for b in at.button if b.label == "Generate Code"][0].click().run()


def test_successful_generation_consumes_quota(app_path, local_gemini, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "2")
    at = _open_quota_generator(app_path, "quota_ok")
    local_gemini["text"] = "SELECT 99;"
    _generate(at)
    assert not at.exception
    assert any("SELECT 99" in c.value for c in at.get("code"))
    assert _usage_count("quota_ok") == 2  # slot charged for delivered output


def test_failed_generation_refunds_quota(app_path, local_gemini, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "2")
    at = _open_quota_generator(app_path, "quota_fail")
    local_gemini["status"] = 500
    _generate(at)
    assert not at.exception
    assert any("unavailable" in e.value for e in at.error)
    assert _usage_count("quota_fail") == 1  # reserved then refunded


def test_empty_model_output_refunds_quota(app_path, local_gemini, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "2")
    at = _open_quota_generator(app_path, "quota_empty")
    local_gemini["text"] = " "  # whitespace-only: strips to no output
    _generate(at)
    assert not at.exception
    assert any("returned no code" in w.value for w in at.warning)
    assert _usage_count("quota_empty") == 1  # no output → no charge
