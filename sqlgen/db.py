"""Database persistence: SQLite by default, PostgreSQL when DATABASE_URL is set.

SQLite remains the default for local/legacy use. PostgreSQL is supported for
deployment. All schema changes are additive.
"""

import os
import sqlite3
from contextlib import closing


def _database_url():
    return (os.environ.get('DATABASE_URL') or '').strip()


def is_postgres():
    url = _database_url()
    return url.startswith('postgres://') or url.startswith('postgresql://')


class _PgCursorWrapper:
    def __init__(self, cur):
        self._cur = cur
        self.lastrowid = None
    def fetchone(self):
        return self._cur.fetchone()
    def fetchall(self):
        return self._cur.fetchall()
    def fetchmany(self, n=None):
        return self._cur.fetchmany(n) if n is not None else self._cur.fetchmany()
    @property
    def rowcount(self):
        return self._cur.rowcount
    @property
    def description(self):
        return self._cur.description
    def __iter__(self):
        return iter(self._cur)


class _PgConnWrapper:
    def __init__(self, conn):
        self._conn = conn
        self._closed = False
    def execute(self, sql, params=()):
        sql = _translate_sql(sql)
        stripped = sql.strip().upper()
        if stripped in ('BEGIN IMMEDIATE', 'BEGIN EXCLUSIVE', 'BEGIN'):
            return _PgCursorWrapper(self._conn.cursor())
        cur = self._conn.cursor()
        # add RETURNING id for inserts into tables with serial id when not present
        if stripped.startswith('INSERT') and 'RETURNING' not in stripped:
            # only for known tables
            for tbl in ('history', 'favourites', 'revisions', 'users'):
                if stripped.startswith(f'INSERT INTO {tbl}'.upper()) or stripped.startswith(f'INSERT INTO "{tbl}"'.upper()):
                    sql = sql.rstrip().rstrip(';') + ' RETURNING id'
                    break
        cur.execute(sql, params)
        w = _PgCursorWrapper(cur)
        if stripped.startswith('INSERT') and 'RETURNING ID' in sql.upper():
            try:
                row = cur.fetchone()
                if row is not None:
                    w.lastrowid = row['id'] if isinstance(row, dict) else row[0]
            except Exception:
                w.lastrowid = None
        return w
    def executemany(self, sql, params_seq):
        sql = _translate_sql(sql)
        cur = self._conn.cursor()
        cur.executemany(sql, params_seq)
        return cur
    def commit(self):
        if not self._closed:
            self._conn.commit()
    def rollback(self):
        if not self._closed:
            self._conn.rollback()
    def close(self):
        if not self._closed:
            try:
                self._conn.close()
            finally:
                self._closed = True
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc, tb):
        if not self._closed:
            if exc_type:
                self._conn.rollback()
            else:
                self._conn.commit()
        # don't close here to support `with closing(get_db()) as conn, conn:` pattern
        return False


def _translate_sql(sql):
    # Convert qmark placeholders to %s for psycopg.
    # Simple conversion: replace ? with %s when not inside quotes.
    out = []
    in_single = False
    in_double = False
    i = 0
    while i < len(sql):
        ch = sql[i]
        if ch == "'" and not in_double:
            in_single = not in_single
            out.append(ch)
        elif ch == '"' and not in_single:
            in_double = not in_double
            out.append(ch)
        elif ch == '?' and not in_single and not in_double:
            out.append('%s')
        else:
            out.append(ch)
        i += 1
    s = ''.join(out)
    # DDL adjustments
    s = s.replace('INTEGER PRIMARY KEY AUTOINCREMENT', 'BIGSERIAL PRIMARY KEY')
    s = s.replace('REAL NOT NULL DEFAULT 0', 'DOUBLE PRECISION NOT NULL DEFAULT 0')
    s = s.replace('REAL NOT NULL', 'DOUBLE PRECISION NOT NULL')
    s = s.replace('INSERT OR IGNORE', 'INSERT')
    # Add ON CONFLICT DO NOTHING for simple INSERT ... VALUES ... patterns where OR IGNORE was used.
    # We handle specific known cases.
    return s


def _pg_connect(row_factory=None):
    import psycopg
    url = _database_url()
    conn = psycopg.connect(url)
    if row_factory is not None:
        conn.row_factory = row_factory
    return _PgConnWrapper(conn)


def get_db(row_factory=None):
    if is_postgres():
        return _pg_connect(row_factory=row_factory)
    path = os.environ.get('SQLITE_PATH') or 'users.db'
    conn = sqlite3.connect(path)
    if row_factory is not None:
        conn.row_factory = row_factory
    return conn


def init_db():
    """Create all tables if missing. Safe to run on every start."""
    if is_postgres():
        _init_db_postgres()
        return
    with closing(get_db()) as conn, conn:
        # --- Phase 1/2 schema (unchanged) ---
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS generation_usage (
                username TEXT NOT NULL,
                day TEXT NOT NULL,
                count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (username, day)
            )
        """)
        # --- Phase 4 schema (additive) ---
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                operation TEXT NOT NULL,
                language TEXT NOT NULL,
                prompt TEXT NOT NULL,
                input_code TEXT,
                output TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_history_user_time
            ON history (username, created_at DESC)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS favourites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                title TEXT NOT NULL,
                language TEXT NOT NULL,
                code TEXT NOT NULL,
                prompt TEXT,
                created_at REAL NOT NULL,
                UNIQUE (username, code)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_settings (
                username TEXT PRIMARY KEY,
                history_enabled INTEGER NOT NULL DEFAULT 1,
                theme TEXT NOT NULL DEFAULT 'light',
                explanation_style TEXT NOT NULL DEFAULT 'beginner'
            )
        """)
        # --- Phase 7G schema (additive) ---
        conn.execute("""
            CREATE TABLE IF NOT EXISTS revisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                language TEXT NOT NULL,
                instruction TEXT NOT NULL,
                original_code TEXT NOT NULL,
                revised_code TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_revisions_user_time
            ON revisions (username, created_at DESC)
        """)


def _init_db_postgres():
    ddl = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id BIGSERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS generation_usage (
            username TEXT NOT NULL,
            day TEXT NOT NULL,
            count INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (username, day)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS history (
            id BIGSERIAL PRIMARY KEY,
            username TEXT NOT NULL,
            operation TEXT NOT NULL,
            language TEXT NOT NULL,
            prompt TEXT NOT NULL,
            input_code TEXT,
            output TEXT NOT NULL,
            created_at DOUBLE PRECISION NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS idx_history_user_time ON history (username, created_at DESC)",
        """
        CREATE TABLE IF NOT EXISTS favourites (
            id BIGSERIAL PRIMARY KEY,
            username TEXT NOT NULL,
            title TEXT NOT NULL,
            language TEXT NOT NULL,
            code TEXT NOT NULL,
            prompt TEXT,
            created_at DOUBLE PRECISION NOT NULL,
            UNIQUE (username, code)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS user_settings (
            username TEXT PRIMARY KEY,
            history_enabled INTEGER NOT NULL DEFAULT 1,
            theme TEXT NOT NULL DEFAULT 'light',
            explanation_style TEXT NOT NULL DEFAULT 'beginner'
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS revisions (
            id BIGSERIAL PRIMARY KEY,
            username TEXT NOT NULL,
            language TEXT NOT NULL,
            instruction TEXT NOT NULL,
            original_code TEXT NOT NULL,
            revised_code TEXT NOT NULL,
            created_at DOUBLE PRECISION NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS idx_revisions_user_time ON revisions (username, created_at DESC)",
    ]
    conn = get_db()
    try:
        for stmt in ddl:
            conn.execute(stmt)
        conn.commit()
    finally:
        conn.close()


def table_names():
    """Names of the tables present in the current database (tests/diagnostics)."""
    if is_postgres():
        conn = get_db()
        try:
            cur = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
            rows = cur.fetchall()
            out = []
            for r in rows:
                out.append(r['table_name'] if isinstance(r, dict) else r[0])
            return out
        finally:
            conn.close()
    with closing(get_db()) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [name for (name,) in rows]
