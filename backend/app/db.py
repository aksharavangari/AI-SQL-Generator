import os
import sqlite3
import time
import secrets
from contextlib import contextmanager
from pathlib import Path

from .config import SQLITE_PATH


def _is_postgres():
    url = (os.environ.get('DATABASE_URL') or '').strip()
    return url.startswith('postgres://') or url.startswith('postgresql://')


def _connect():
    if _is_postgres():
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(os.environ['DATABASE_URL'])
        conn.row_factory = dict_row
        return conn
    db_path = os.environ.get('SQLITE_PATH') or 'users.db'
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_web_db():
    # Ensure base app tables exist by reusing existing init
    import sys
    root = str(Path(__file__).resolve().parents[2])
    if root not in sys.path:
        sys.path.insert(0, root)
    from sqlgen import db as base_db
    base_db.init_db()
    with get_db() as conn:
        if _is_postgres():
            conn.execute("""
                CREATE TABLE IF NOT EXISTS web_sessions (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL,
                    last_seen DOUBLE PRECISION NOT NULL,
                    expires_at DOUBLE PRECISION NOT NULL,
                    csrf_token TEXT NOT NULL
                )
            """)
        else:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS web_sessions (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    last_seen REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    csrf_token TEXT NOT NULL
                )
            """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_web_sessions_user ON web_sessions(username)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_web_sessions_expires ON web_sessions(expires_at)")


def create_session(username: str, ttl_seconds: int) -> dict:
    now = time.time()
    sid = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    with get_db() as conn:
        conn.execute(
            "INSERT INTO web_sessions(id,username,created_at,last_seen,expires_at,csrf_token) VALUES(%s,%s,%s,%s,%s,%s)" if _is_postgres() else "INSERT INTO web_sessions(id,username,created_at,last_seen,expires_at,csrf_token) VALUES(?,?,?,?,?,?)",
            (sid, username, now, now, now + ttl_seconds, csrf),
        )
    return {"id": sid, "csrf_token": csrf, "expires_at": now + ttl_seconds}


def get_session(sid: str):
    if not sid:
        return None
    with get_db() as conn:
        q = "SELECT * FROM web_sessions WHERE id=%s" if _is_postgres() else "SELECT * FROM web_sessions WHERE id=?"
        row = conn.execute(q, (sid,)).fetchone()
    if not row:
        return None
    data = dict(row)
    if data["expires_at"] < time.time():
        delete_session(sid)
        return None
    return data


def touch_session(sid: str, ttl_seconds: int):
    now = time.time()
    with get_db() as conn:
        q = "UPDATE web_sessions SET last_seen=%s, expires_at=%s WHERE id=%s" if _is_postgres() else "UPDATE web_sessions SET last_seen=?, expires_at=? WHERE id=?"
        conn.execute(q, (now, now + ttl_seconds, sid))


def delete_session(sid: str):
    with get_db() as conn:
        q = "DELETE FROM web_sessions WHERE id=%s" if _is_postgres() else "DELETE FROM web_sessions WHERE id=?"
        conn.execute(q, (sid,))


def delete_user_sessions(username: str):
    with get_db() as conn:
        q = "DELETE FROM web_sessions WHERE username=%s" if _is_postgres() else "DELETE FROM web_sessions WHERE username=?"
        conn.execute(q, (username,))
