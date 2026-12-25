"""Per-user history, favourites, settings and dashboard statistics.

Privacy rules enforced here:

* every read and write is scoped by username — one account can never see
  or delete another account's rows (verified by tests);
* credentials, API keys, database connection secrets and session state
  are never written to these tables or to any log — only the prompt, the
  code the user asked for, the dialect and a timestamp;
* users control storage themselves: history can be disabled per account
  (Settings) and deleted in full at any time.
"""

import sqlite3
import time
from contextlib import closing

from .db import get_db

OPERATIONS = ("generate", "explain", "correct", "optimize")


# ---------------------------------------------------------------------------
# Settings.
# ---------------------------------------------------------------------------

def get_settings(username):
    """Return {'history_enabled': bool, 'theme': str, 'explanation_style': str}."""
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT history_enabled, theme, explanation_style "
            "FROM user_settings WHERE username=?",
            (username,),
        ).fetchone()
    if row is None:
        return {"history_enabled": True, "theme": "light",
                "explanation_style": "beginner"}
    return {
        "history_enabled": bool(row[0]),
        "theme": row[1] if row[1] in ("light", "dark") else "light",
        "explanation_style": row[2] if row[2] in ("beginner", "technical")
        else "beginner",
    }


def _upsert_setting(username, column, value):
    with closing(get_db()) as conn, conn:
        conn.execute(
            "INSERT INTO user_settings (username, history_enabled, theme, "
            "explanation_style) VALUES (?, 1, 'light', 'beginner') "
            "ON CONFLICT(username) DO NOTHING",
            (username,),
        )
        conn.execute(
            f"UPDATE user_settings SET {column}=? WHERE username=?",
            (value, username),
        )


def history_enabled(username):
    return get_settings(username)["history_enabled"]


def set_history_enabled(username, enabled):
    _upsert_setting(username, "history_enabled", 1 if enabled else 0)


def get_theme(username):
    return get_settings(username)["theme"]


def set_theme(username, theme):
    _upsert_setting(username, "theme", "dark" if theme == "dark" else "light")


def get_explanation_style(username):
    return get_settings(username)["explanation_style"]


def set_explanation_style(username, style):
    _upsert_setting(
        username, "explanation_style",
        "technical" if style == "technical" else "beginner",
    )


# ---------------------------------------------------------------------------
# History.
# ---------------------------------------------------------------------------

def save_history(username, operation, language, prompt, output,
                 input_code=None):
    """Persist one successful AI operation for this user.

    Returns the new row id, or None when storage is disabled for the
    account (the user's privacy choice) or the input is invalid.
    """
    if operation not in OPERATIONS:
        raise ValueError(f"unknown operation: {operation!r}")
    if not history_enabled(username):
        return None
    if not output or not str(output).strip():
        return None
    now = time.time()
    with closing(get_db()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO history (username, operation, language, prompt, "
            "input_code, output, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (username, operation, language, prompt or "",
             input_code or None, output, now),
        )
        return cur.lastrowid


def list_history(username, search=None, language=None, operation=None,
                 limit=200):
    """This user's history newest-first, optionally filtered.

    `search` matches the prompt (case-insensitive). `language` and
    `operation` are exact matches. Returns tuples suitable for display.
    """
    sql = ("SELECT id, operation, language, prompt, input_code, output, "
           "created_at FROM history WHERE username=?")
    params = [username]
    if language:
        sql += " AND language=?"
        params.append(language)
    if operation:
        if operation not in OPERATIONS:
            return []
        sql += " AND operation=?"
        params.append(operation)
    if search and search.strip():
        sql += " AND LOWER(prompt) LIKE LOWER(?)"
        params.append(f"%{search.strip()}%")
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(int(limit))
    with closing(get_db()) as conn:
        return conn.execute(sql, params).fetchall()


def delete_history(username, entry_id):
    """Delete one entry. Only the owner can delete it. Returns True if removed."""
    with closing(get_db()) as conn, conn:
        cur = conn.execute(
            "DELETE FROM history WHERE id=? AND username=?",
            (int(entry_id), username),
        )
        return cur.rowcount == 1


def clear_history(username):
    """Delete every history entry for this user. Returns the count removed."""
    with closing(get_db()) as conn, conn:
        cur = conn.execute("DELETE FROM history WHERE username=?", (username,))
        return cur.rowcount


def history_count(username):
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM history WHERE username=?", (username,)
        ).fetchone()
    return row[0]


# ---------------------------------------------------------------------------
# Favourites.
# ---------------------------------------------------------------------------

def add_favourite(username, title, language, code, prompt=None):
    """Save code as a favourite. Returns (ok, error_message)."""
    title = (title or "").strip()
    code = (code or "").strip()
    if not title:
        return False, "Give the favourite a short title."
    if len(title) > 80:
        return False, "Title must be 80 characters or fewer."
    if not code:
        return False, "There is no code to save."
    with closing(get_db()) as conn, conn:
        try:
            conn.execute(
                "INSERT INTO favourites (username, title, language, code, "
                "prompt, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (username, title, language, code, prompt, time.time()),
            )
        except sqlite3.IntegrityError:
            return False, "You have already saved this exact code."
    return True, ""


def list_favourites(username, language=None):
    """This user's favourites, newest-first."""
    sql = ("SELECT id, title, language, code, prompt, created_at "
           "FROM favourites WHERE username=?")
    params = [username]
    if language:
        sql += " AND language=?"
        params.append(language)
    sql += " ORDER BY created_at DESC"
    with closing(get_db()) as conn:
        return conn.execute(sql, params).fetchall()


def delete_favourite(username, favourite_id):
    """Delete one favourite. Only the owner can delete it."""
    with closing(get_db()) as conn, conn:
        cur = conn.execute(
            "DELETE FROM favourites WHERE id=? AND username=?",
            (int(favourite_id), username),
        )
        return cur.rowcount == 1


def get_favourite(username, favourite_id):
    with closing(get_db()) as conn:
        return conn.execute(
            "SELECT id, title, language, code, prompt, created_at "
            "FROM favourites WHERE id=? AND username=?",
            (int(favourite_id), username),
        ).fetchone()


# ---------------------------------------------------------------------------
# Dashboard statistics (derived only from stored rows).
# ---------------------------------------------------------------------------

def dashboard_stats(username):
    """Aggregate this user's stored activity.

    Every number comes straight from the database — nothing is estimated,
    cached or fabricated. With history disabled the activity sections are
    simply empty (and the UI says so).
    """
    with closing(get_db()) as conn:
        total_ops = conn.execute(
            "SELECT COUNT(*) FROM history WHERE username=?", (username,)
        ).fetchone()[0]
        by_operation = dict(conn.execute(
            "SELECT operation, COUNT(*) FROM history WHERE username=? "
            "GROUP BY operation",
            (username,),
        ).fetchall())
        by_language = dict(conn.execute(
            "SELECT language, COUNT(*) FROM history WHERE username=? "
            "GROUP BY language",
            (username,),
        ).fetchall())
        recent = conn.execute(
            "SELECT operation, language, prompt, created_at FROM history "
            "WHERE username=? ORDER BY created_at DESC LIMIT 8",
            (username,),
        ).fetchall()
        fav_count = conn.execute(
            "SELECT COUNT(*) FROM favourites WHERE username=?", (username,)
        ).fetchone()[0]
        first_seen = conn.execute(
            "SELECT MIN(created_at) FROM history WHERE username=?", (username,)
        ).fetchone()[0]

    sql_total = sum(count for lang, count in by_language.items()
                    if lang != "Python")
    python_total = by_language.get("Python", 0)
    return {
        "total_operations": total_ops,
        "total_generations": by_operation.get("generate", 0),
        "by_operation": {op: by_operation.get(op, 0) for op in OPERATIONS},
        "by_language": by_language,
        "sql_generations": sql_total,
        "python_generations": python_total,
        "recent": recent,
        "favourites": fav_count,
        "first_activity": first_seen,
        "history_rows": total_ops,
    }


# --- Revisions (Phase 7G follow-up assistant) ---

def save_revision(username, language, instruction, original_code, revised_code):
    from .db import get_db
    import time
    with closing(get_db()) as conn, conn:
        conn.execute(
            """INSERT INTO revisions
               (username, language, instruction, original_code, revised_code, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, language, instruction, original_code, revised_code, time.time()),
        )


def list_revisions(username, limit=20):
    from .db import get_db
    with closing(get_db()) as conn:
        rows = conn.execute(
            """SELECT id, language, instruction, original_code, revised_code, created_at
               FROM revisions WHERE username = ? ORDER BY created_at DESC LIMIT ?""",
            (username, int(limit)),
        ).fetchall()
    return [dict(id=r[0], language=r[1], instruction=r[2], original_code=r[3], revised_code=r[4], created_at=r[5]) for r in rows]


def clear_revisions(username):
    from .db import get_db
    with closing(get_db()) as conn, conn:
        conn.execute("DELETE FROM revisions WHERE username = ?", (username,))
