"""Authentication: password hashing, registration, login and rate limiting.

Security properties (verified by tests/test_auth.py and tests/test_security.py):

* passwords use PBKDF2-HMAC-SHA256 with a random salt, 600,000 iterations;
* legacy sha256 accounts are upgraded transparently on successful login;
* usernames are matched case-insensitively for duplicates, inside the same
  write transaction as the INSERT (race-free);
* failed logins are rate-limited per account with a lockout window;
* the optional admin account is configured via APP_ADMIN_PASSWORD only —
  legacy seeded admin rows can never authenticate.
"""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing

try:
    import streamlit as st
except Exception:
    class _StFallback:
        def cache_resource(self, fn=None, **kwargs):
            if fn is None:
                return lambda f: f
            return fn
    st = _StFallback()

from . import config
from .db import get_db

ITERATIONS = 600_000
# 3-32 chars: letters, digits, underscore first; then also "." and "-".
USERNAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{2,31}$")


# ---------------------------------------------------------------------------
# Password hashing.
# ---------------------------------------------------------------------------

def hash_password(password):
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${key.hex()}"


def verify_password(password, stored):
    try:
        algorithm, count, salt, expected = stored.split("$")
        if algorithm != "pbkdf2_sha256" or int(count) != ITERATIONS:
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), ITERATIONS
        )
        return hmac.compare_digest(derived, bytes.fromhex(expected))
    except (ValueError, AttributeError):
        return False


# ---------------------------------------------------------------------------
# Login attempt rate limiting (shared across sessions, per username).
# ---------------------------------------------------------------------------

# NOTE: this store is deliberately in-memory (st.cache_resource): it resets
# on process restart and is per-process under multi-worker deployments. That
# is an accepted trade-off for this single-process app — documented in the
# Phase 2 report — and avoids writing attacker-controlled usernames to disk.
@st.cache_resource
def _attempt_store():
    return {"lock": threading.Lock(), "failures": {}}


def _account_key(username):
    """Case-insensitive per-account key for rate-limit records."""
    return username.casefold()


def login_lock_remaining(username):
    """Seconds until this username may try again; 0 when not locked."""
    store = _attempt_store()
    key = _account_key(username)
    with store["lock"]:
        record = store["failures"].get(key)
        if not record:
            return 0.0
        now = time.time()
        if record["locked_until"] > now:
            return record["locked_until"] - now
        if record["locked_until"]:
            # Lockout expired: start a fresh window.
            record["count"] = 0
            record["locked_until"] = 0.0
        return 0.0


def _record_login_failure(username):
    store = _attempt_store()
    key = _account_key(username)
    with store["lock"]:
        now = time.time()
        record = store["failures"].setdefault(
            key, {"count": 0, "locked_until": 0.0}
        )
        if record["locked_until"]:
            if now < record["locked_until"]:
                return
            record["count"] = 0
            record["locked_until"] = 0.0
        record["count"] += 1
        if record["count"] >= config.login_max_attempts():
            record["locked_until"] = now + config.login_lockout_seconds()


def clear_login_failures(username):
    store = _attempt_store()
    with store["lock"]:
        store["failures"].pop(_account_key(username), None)


def reset_login_attempts():
    """Test/support helper: drop all rate-limit state."""
    store = _attempt_store()
    with store["lock"]:
        store["failures"].clear()


# ---------------------------------------------------------------------------
# Registration and login.
# ---------------------------------------------------------------------------

def validate_registration(username, password):
    """Return an error message, or None when the input is acceptable."""
    if not config.registration_enabled():
        return "Registration is currently disabled."
    username = username.strip()
    if not username:
        return "Username is required."
    if not USERNAME_RE.match(username):
        return ("Username must be 3-32 characters and use only letters, digits, "
                "underscore, dot or hyphen (must start with a letter, digit or "
                "underscore).")
    if username.casefold() == "admin":
        return "That username is reserved."
    if not password.strip():
        return "Password is required."
    min_len = config.registration_min_password_length()
    if len(password) < min_len:
        return f"Password must be at least {min_len} characters."
    with closing(get_db()) as conn:
        existing = conn.execute("SELECT username FROM users").fetchall()
    if any(name.casefold() == username.casefold() for name, in existing):
        return "That username is already taken (usernames are case-insensitive)."
    return None


def register_user(username, password):
    """Validate and create an ordinary account. Returns (ok, error_message)."""
    error = validate_registration(username, password)
    if error:
        return False, error
    username = username.strip()
    # PBKDF2 is intentionally slow; hash before acquiring the write lock so
    # concurrent registrations are not blocked during key derivation.
    hashed = hash_password(password)
    try:
        with closing(get_db()) as conn:
            # Serialize concurrent registrations: SQLite's UNIQUE on username
            # is case-sensitive only, so the case-insensitive duplicate check
            # must share one write transaction with the INSERT (Streamlit
            # runs sessions in threads, so two "Alice"/"alice" sign-ups can
            # otherwise interleave between check and insert).
            conn.isolation_level = None  # explicit transaction control
            conn.execute("BEGIN IMMEDIATE")
            try:
                existing = conn.execute("SELECT username FROM users").fetchall()
                if any(name.casefold() == username.casefold() for name, in existing):
                    conn.execute("ROLLBACK")
                    return False, ("That username is already taken "
                                   "(usernames are case-insensitive).")
                conn.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    (username, hashed, "user"),
                )
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
        return True, ""
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    except sqlite3.OperationalError:
        # Contended write lock (BEGIN IMMEDIATE timed out): ask to retry.
        return False, "Registration is busy right now. Please try again."


def login_user(username, password):
    username = username.strip()
    if not username or not password:
        return None
    if login_lock_remaining(username) > 0:
        return None
    # The optional administrator is configured locally. Never trust a legacy
    # seeded admin record, even when an old users.db is present.
    if username.casefold() == "admin":
        configured = os.environ.get("APP_ADMIN_PASSWORD", "")
        if configured.strip() and hmac.compare_digest(password.encode(), configured.encode()):
            clear_login_failures(username)
            return "admin", "admin"
        _record_login_failure(username)
        return None

    with closing(get_db()) as conn, conn:
        row = conn.execute(
            "SELECT id, password FROM users WHERE username=? AND role='user'",
            (username,),
        ).fetchone()
        if not row or not isinstance(row[1], str):
            _record_login_failure(username)
            return None
        user_id, stored = row
        if verify_password(password, stored):
            clear_login_failures(username)
            return username, "user"
        # Upgrade a legacy ordinary account only after a successful login.
        if len(stored) == 64 and stored.isascii() and hmac.compare_digest(
            stored, hashlib.sha256(password.encode()).hexdigest()
        ):
            changed = conn.execute(
                "UPDATE users SET password=? WHERE id=? AND password=? AND role='user'",
                (hash_password(password), user_id, stored),
            )
            if changed.rowcount == 1:
                clear_login_failures(username)
                return username, "user"
    _record_login_failure(username)
    return None


def get_user(username: str):
    clean = (username or "").strip()
    if not clean:
        return None
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT id, username, role FROM users WHERE LOWER(username)=LOWER(?)",
            (clean,),
        ).fetchone()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "role": row[2]}


def get_all_users():
    with closing(get_db()) as conn:
        return conn.execute(
            "SELECT id, username, role FROM users WHERE role='user' ORDER BY id"
        ).fetchall()
