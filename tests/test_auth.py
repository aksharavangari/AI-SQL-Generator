"""Unit tests for authentication: hashing, registration, login, admin, legacy.

Sanitized from the Phase 1 suite: portable paths, per-test isolated
databases, updated for the Phase 2 validation rules (register_user now
returns (ok, error_message)).
"""

import hashlib

import pytest


# ---------- password hashing ----------

def test_hash_password_format(app):
    stored = app.hash_password("s3cret!")
    algo, count, salt, key = stored.split("$")
    assert algo == "pbkdf2_sha256"
    assert int(count) == 600_000
    assert len(salt) == 32 and len(key) == 64  # 16-byte salt, SHA-256 digest hex


def test_hash_password_random_salt(app):
    assert app.hash_password("same") != app.hash_password("same")


def test_verify_password_roundtrip(app):
    stored = app.hash_password("hunter2")
    assert app.verify_password("hunter2", stored) is True
    assert app.verify_password("wrong", stored) is False


@pytest.mark.parametrize("bad", ["", "pbkdf2_sha256$x$y$z", "sha256$1$ab$cd", None, "a$b"])
def test_verify_password_malformed(app, bad):
    assert app.verify_password("x", bad) is False


# ---------- registration ----------

def test_register_and_duplicate(app):
    ok, _ = app.register_user("alice", "Password123")
    assert ok is True
    ok, err = app.register_user("alice", "OtherPass1")
    assert ok is False and "taken" in err
    ok, _ = app.register_user("  bob  ", "Password123")  # stripped on store
    assert ok is True
    ok, _ = app.register_user("bob", "Password123")  # exact dup after strip
    assert ok is False


def test_register_rejects_case_confusing_duplicates(app):
    ok, _ = app.register_user("CarolCase", "Password123")
    assert ok is True
    for variant in ("carolcase", "CAROLCASE", "Carolcase"):
        ok, err = app.register_user(variant, "Password123")
        assert ok is False and "case-insensitive" in err, variant
    # Original account is untouched and still logs in.
    assert app.login_user("CarolCase", "Password123") == ("CarolCase", "user")


def test_register_validation_messages(app):
    ok, err = app.register_user("", "Password123")
    assert ok is False and "required" in err
    ok, err = app.register_user("   ", "Password123")
    assert ok is False and "required" in err
    ok, err = app.register_user("validname", "")
    assert ok is False and "required" in err
    ok, err = app.register_user("validname", "   ")
    assert ok is False and "required" in err
    ok, err = app.register_user("validname", "short")
    assert ok is False and "at least 8 characters" in err
    ok, err = app.register_user("bad name!", "Password123")
    assert ok is False and "3-32 characters" in err
    ok, err = app.register_user("ab", "Password123")  # too short
    assert ok is False and "3-32 characters" in err
    ok, err = app.register_user("admin", "Password123")
    assert ok is False and "reserved" in err
    ok, err = app.register_user("  Admin  ", "Password123")  # casefold block
    assert ok is False and "reserved" in err
    ok, err = app.register_user("-starts-with-dash", "Password123")
    assert ok is False and "3-32 characters" in err


def test_register_min_password_length_configurable(app, monkeypatch):
    monkeypatch.setenv("REGISTRATION_MIN_PASSWORD_LENGTH", "12")
    ok, err = app.register_user("longpwuser", "Password123")  # 11 chars
    assert ok is False and "at least 12 characters" in err
    ok, _ = app.register_user("longpwuser", "Password123456")
    assert ok is True


def test_register_disabled_by_config(app, monkeypatch):
    monkeypatch.setenv("REGISTRATION_ENABLED", "0")
    ok, err = app.register_user("blockeduser", "Password123")
    assert ok is False and "disabled" in err.lower()
    monkeypatch.setenv("REGISTRATION_ENABLED", "false")
    ok, err = app.register_user("blockeduser", "Password123")
    assert ok is False and "disabled" in err.lower()


def test_register_rejects_sql_injection_username(app):
    evil = "x'); DROP TABLE users;--"
    ok, err = app.register_user(evil, "Password123")
    assert ok is False and "3-32 characters" in err
    # Table still exists and is usable.
    assert app.register_user("afterattack", "Password123")[0] is True


def test_login_works_for_parameterized_odd_username(app):
    # Login never validates charset (existing accounts must keep working);
    # the query must stay parameterized for arbitrary stored names.
    evil = "x'); DROP TABLE users;--"
    with app.get_db() as conn, conn:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (evil, app.hash_password("Password123"), "user"),
        )
    assert app.login_user(evil, "Password123") == (evil, "user")
    assert app.login_user("nobody", "Password123") is None


# ---------- login ----------

def test_login_valid_and_invalid(app):
    app.register_user("alice", "Password123")
    assert app.login_user("alice", "Password123") == ("alice", "user")
    assert app.login_user("alice", "badpass") is None
    assert app.login_user("nobody", "Password123") is None
    assert app.login_user("", "Password123") is None
    assert app.login_user("alice", "") is None
    assert app.login_user("  alice  ", "Password123") == ("alice", "user")


def test_login_never_returns_admin_from_db(app):
    # Even a legacy admin row in the users table must not authenticate.
    with app.get_db() as conn, conn:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("legacy_admin", app.hash_password("oldpw"), "admin"),
        )
    assert app.login_user("legacy_admin", "oldpw") is None
    # The admin username path only ever consults the environment.
    import os
    os.environ["APP_ADMIN_PASSWORD"] = "StrongAdminPass!42"
    try:
        assert app.login_user("admin", "wrong") is None
        assert app.login_user("admin", "StrongAdminPass!42") == ("admin", "admin")
    finally:
        del os.environ["APP_ADMIN_PASSWORD"]
    assert app.login_user("admin", "StrongAdminPass!42") is None  # env removed


def test_legacy_sha256_upgrade_on_login(app):
    legacy_hash = hashlib.sha256("legacypw".encode()).hexdigest()
    with app.get_db() as conn, conn:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("carol", legacy_hash, "user"),
        )
    assert app.login_user("carol", "legacypw") == ("carol", "user")  # login + upgrade
    with app.get_db() as conn:
        stored = conn.execute(
            "SELECT password FROM users WHERE username='carol'"
        ).fetchone()[0]
    assert stored.startswith("pbkdf2_sha256$")
    assert app.login_user("carol", "legacypw") == ("carol", "user")  # new format
    assert app.login_user("carol", "wrong") is None  # wrong pw does not upgrade


def test_get_all_users_excludes_admin_rows(app):
    app.register_user("dave", "Password123")
    app.register_user("erin", "Password123")
    with app.get_db() as conn, conn:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("hidden_admin", app.hash_password("x"), "admin"),
        )
    users = app.get_all_users()
    names = [u[1] for u in users]
    assert "dave" in names and "erin" in names
    assert "hidden_admin" not in names
    assert all(u[2] == "user" for u in users)
