"""Security feature tests: rate limiting, session timeout, registration
controls, generation limits. All offline and deterministic."""

import time


# ---------- login attempt rate limiting ----------

def test_rate_limit_locks_after_max_attempts(app, monkeypatch):
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "3")
    monkeypatch.setenv("LOGIN_LOCKOUT_SECONDS", "60")
    app.register_user("rluser", "Password123")
    for _ in range(3):
        assert app.login_user("rluser", "wrongpass") is None
    assert app.login_lock_remaining("rluser") > 0
    # Correct password is refused while locked.
    assert app.login_user("rluser", "Password123") is None
    # Lockout eventually expires (simulate by rewinding the timestamp).
    store = app._attempt_store()
    with store["lock"]:
        store["failures"]["rluser"]["locked_until"] = time.time() - 1
    assert app.login_lock_remaining("rluser") == 0
    assert app.login_user("rluser", "Password123") == ("rluser", "user")


def test_rate_limit_resets_on_successful_login(app, monkeypatch):
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "3")
    app.register_user("resetuser", "Password123")
    assert app.login_user("resetuser", "wrong1") is None
    assert app.login_user("resetuser", "wrong2") is None
    assert app.login_user("resetuser", "Password123") == ("resetuser", "user")
    # Counter cleared: two more failures must not lock the account.
    assert app.login_user("resetuser", "wrong1") is None
    assert app.login_user("resetuser", "wrong2") is None
    assert app.login_lock_remaining("resetuser") == 0


def test_rate_limit_is_per_username(app, monkeypatch):
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "2")
    app.register_user("userone", "Password123")
    app.register_user("usertwo", "Password123")
    assert app.login_user("userone", "wrong1") is None
    assert app.login_user("userone", "wrong2") is None
    assert app.login_lock_remaining("userone") > 0
    # Unrelated account is unaffected.
    assert app.login_lock_remaining("usertwo") == 0
    assert app.login_user("usertwo", "Password123") == ("usertwo", "user")


def test_rate_limit_covers_admin_login(app, monkeypatch):
    monkeypatch.setenv("APP_ADMIN_PASSWORD", "AdminPass!234")
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "2")
    assert app.login_user("admin", "wrong1") is None
    assert app.login_user("admin", "wrong2") is None
    assert app.login_lock_remaining("admin") > 0
    # Correct admin password is refused while locked.
    assert app.login_user("admin", "AdminPass!234") is None


def test_reset_login_attempts_helper(app, monkeypatch):
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "1")
    app.register_user("helperuser", "Password123")
    assert app.login_user("helperuser", "wrong") is None
    assert app.login_lock_remaining("helperuser") > 0
    app.reset_login_attempts()
    assert app.login_lock_remaining("helperuser") == 0
    assert app.login_user("helperuser", "Password123") == ("helperuser", "user")


# ---------- session inactivity timeout ----------

def test_session_timeout_clears_stale_session(app, monkeypatch):
    monkeypatch.setenv("SESSION_TIMEOUT_SECONDS", "60")
    st = app.st
    st.session_state["logged_in"] = True
    st.session_state["username"] = "someone"
    st.session_state["role"] = "user"
    st.session_state["last_activity"] = time.time() - 120  # 2 min idle
    assert app.session_alive() is False
    assert st.session_state.get("logged_in") is None
    assert st.session_state.get("username") is None  # sensitive data cleared
    assert st.session_state.get("session_expired") is True


def test_session_timeout_keeps_active_session(app, monkeypatch):
    monkeypatch.setenv("SESSION_TIMEOUT_SECONDS", "60")
    st = app.st
    st.session_state["logged_in"] = True
    st.session_state["username"] = "someone"
    st.session_state["last_activity"] = time.time() - 10  # recently active
    assert app.session_alive() is True
    assert st.session_state["logged_in"] is True
    # Activity timestamp refreshed for the next check.
    assert st.session_state["last_activity"] >= time.time() - 2


def test_session_timeout_disabled_with_zero(app, monkeypatch):
    monkeypatch.setenv("SESSION_TIMEOUT_SECONDS", "0")
    st = app.st
    st.session_state["logged_in"] = True
    st.session_state["last_activity"] = time.time() - 999999
    assert app.session_alive() is True
    assert st.session_state["logged_in"] is True


def test_session_alive_noop_when_logged_out(app, monkeypatch):
    monkeypatch.setenv("SESSION_TIMEOUT_SECONDS", "60")
    st = app.st
    st.session_state.clear()
    assert app.session_alive() is True


def test_session_alive_expires_when_activity_timestamp_missing(app, monkeypatch):
    # logged_in without last_activity is an inconsistent state (the login
    # path always sets it); it must not grant a session that never expires.
    monkeypatch.setenv("SESSION_TIMEOUT_SECONDS", "60")
    st = app.st
    st.session_state["logged_in"] = True
    st.session_state["username"] = "someone"
    assert app.session_alive() is False
    assert st.session_state.get("logged_in") is None
    assert st.session_state.get("session_expired") is True


# ---------- generation limits ----------

def test_generation_limit_tracking(app, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "2")
    app.register_user("limited", "Password123")
    assert app.generation_remaining("limited") == 2
    assert app.record_generation("limited") is True
    assert app.generation_remaining("limited") == 1
    assert app.record_generation("limited") is True
    assert app.generation_remaining("limited") == 0
    assert app.generation_used_today("limited") == 2
    # At the limit the atomic increment is rejected: no overshoot even if
    # two sessions raced past the UI gate.
    assert app.record_generation("limited") is False
    assert app.generation_used_today("limited") == 2


def test_generation_release_refunds_slot(app, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "2")
    app.register_user("refunduser", "Password123")
    assert app.record_generation("refunduser") is True
    assert app.generation_remaining("refunduser") == 1
    app.release_generation("refunduser")
    assert app.generation_remaining("refunduser") == 2
    # Extra refunds never drive the stored count below zero.
    app.release_generation("refunduser")
    app.release_generation("refunduser")
    assert app.generation_used_today("refunduser") == 0


def test_generation_usage_rows_purged_after_31_days(app, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "5")
    app.register_user("oldrows", "Password123")
    with app.get_db() as conn, conn:
        conn.execute(
            "INSERT INTO generation_usage (username, day, count) VALUES (?, ?, ?)",
            ("oldrows", "2000-01-01", 3),
        )
    app.record_generation("oldrows")  # purge runs on the write path
    with app.get_db() as conn:
        days = [d for d, in conn.execute(
            "SELECT day FROM generation_usage WHERE username='oldrows'"
        ).fetchall()]
    assert days == [app._local_day()]  # ancient row gone, today's kept


def test_generation_limit_unlimited_when_zero(app, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "0")
    app.register_user("unlimited", "Password123")
    assert app.generation_remaining("unlimited") is None
    assert app.record_generation("unlimited") is True  # granted, nothing charged
    assert app.generation_remaining("unlimited") is None


def test_generation_usage_is_per_user(app, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "1")
    app.register_user("usera", "Password123")
    app.register_user("userb", "Password123")
    app.record_generation("usera")
    assert app.generation_remaining("usera") == 0
    assert app.generation_remaining("userb") == 1


def test_generation_usage_is_per_day(app, monkeypatch):
    monkeypatch.setenv("GENERATION_DAILY_LIMIT", "1")
    app.register_user("daily", "Password123")
    app.record_generation("daily")
    assert app.generation_remaining("daily") == 0
    # Backdate yesterday's row: today's quota must be fresh again.
    with app.get_db() as conn, conn:
        conn.execute(
            "UPDATE generation_usage SET day='2000-01-01' WHERE username='daily'"
        )
    assert app.generation_remaining("daily") == 1


def test_input_length_limit_config(app):
    assert app.generation_max_input_chars() == 4000  # default
    import os
    os.environ["GENERATION_MAX_INPUT_CHARS"] = "100"
    try:
        assert app.generation_max_input_chars() == 100
    finally:
        del os.environ["GENERATION_MAX_INPUT_CHARS"]


# ---------- config parsing robustness ----------

def test_env_int_invalid_falls_back_to_default(app, monkeypatch):
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "not-a-number")
    assert app.login_max_attempts() == 5
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "-3")  # clamped to minimum
    assert app.login_max_attempts() == 1


def test_env_flag_invalid_falls_back_to_default(app, monkeypatch):
    monkeypatch.setenv("REGISTRATION_ENABLED", "banana")
    assert app.registration_enabled() is True  # default
    monkeypatch.setenv("REGISTRATION_ENABLED", "off")
    assert app.registration_enabled() is False
