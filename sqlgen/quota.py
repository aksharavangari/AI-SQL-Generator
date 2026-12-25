"""Per-user daily generation quota (shared by every AI operation)."""

import time
from contextlib import closing

from . import config
from .db import get_db


def _local_day():
    return time.strftime("%Y-%m-%d")


def generation_used_today(username):
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT count FROM generation_usage WHERE username=? AND day=?",
            (username, _local_day()),
        ).fetchone()
    return row[0] if row else 0


def record_generation(username):
    """Atomically consume one generation slot.

    The increment is conditional (`count < limit`), so concurrent sessions
    of the same user cannot push the stored count past GENERATION_DAILY_LIMIT.
    Returns True when a slot was granted (or the quota is unlimited).
    Also purges usage rows older than 31 days so the table cannot grow
    without bound on a long-lived deployment.
    """
    limit = config.generation_daily_limit()
    cutoff = time.strftime("%Y-%m-%d", time.localtime(time.time() - 31 * 86400))
    with closing(get_db()) as conn, conn:
        conn.execute("DELETE FROM generation_usage WHERE day < ?", (cutoff,))
        if limit <= 0:
            return True  # unlimited: nothing to charge
        cur = conn.execute(
            "INSERT INTO generation_usage (username, day, count) VALUES (?, ?, 1) "
            "ON CONFLICT(username, day) DO UPDATE SET count = generation_usage.count + 1 "
            "WHERE generation_usage.count < ?",
            (username, _local_day(), limit),
        )
        return cur.rowcount == 1


def release_generation(username):
    """Refund one consumed slot (generation failed or produced no output)."""
    with closing(get_db()) as conn, conn:
        conn.execute(
            "UPDATE generation_usage SET count = count - 1 "
            "WHERE username=? AND day=? AND count > 0",
            (username, _local_day()),
        )


def generation_remaining(username):
    """Generations left today, or None when unlimited."""
    limit = config.generation_daily_limit()
    if limit <= 0:
        return None
    return max(0, limit - generation_used_today(username))
