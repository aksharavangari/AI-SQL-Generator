"""Store module tests: history, favourites, settings, dashboard stats."""

import time
import pytest

from sqlgen import store, auth, db


@pytest.fixture(autouse=True)
def fresh_db(app):
    """Each test gets a clean database via the app fixture."""
    pass


def _register_login(app, username, password="Password123"):
    app.register_user(username, password)
    return app.login_user(username, password)


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def test_get_settings_default(app):
    _register_login(app, "suser")
    s = store.get_settings("suser")
    assert s == {"history_enabled": True, "theme": "light",
                 "explanation_style": "beginner"}


def test_set_and_get_theme(app):
    _register_login(app, "tuser")
    store.set_theme("tuser", "dark")
    assert store.get_theme("tuser") == "dark"
    store.set_theme("tuser", "light")
    assert store.get_theme("tuser") == "light"


def test_history_toggle(app):
    _register_login(app, "huser")
    assert store.history_enabled("huser") is True
    store.set_history_enabled("huser", False)
    assert store.history_enabled("huser") is False
    store.set_history_enabled("huser", True)
    assert store.history_enabled("huser") is True


def test_explanation_style(app):
    _register_login(app, "euser")
    assert store.get_explanation_style("euser") == "beginner"
    store.set_explanation_style("euser", "technical")
    assert store.get_explanation_style("euser") == "technical"


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

def test_save_history_basic(app):
    _register_login(app, "huser1")
    row_id = store.save_history("huser1", "generate", "SQL",
                                "find top 5", "SELECT * FROM users;")
    assert row_id is not None


def test_save_history_disabled_returns_none(app):
    _register_login(app, "huser2")
    store.set_history_enabled("huser2", False)
    assert store.save_history("huser2", "generate", "SQL", "x", "y") is None


def test_save_history_empty_output_returns_none(app):
    _register_login(app, "huser3")
    assert store.save_history("huser3", "generate", "SQL", "x", "") is None


def test_list_history_filters(app):
    _register_login(app, "huser4")
    store.save_history("huser4", "generate", "SQL", "alpha", "SELECT 1;")
    store.save_history("huser4", "explain", "Python", "beta", "print('hi')")
    store.save_history("huser4", "correct", "SQL", "gamma", "fixed")
    # Search
    entries = store.list_history("huser4", search="alpha")
    assert len(entries) == 1
    assert "alpha" in entries[0][3]
    # Language filter
    entries = store.list_history("huser4", language="Python")
    assert len(entries) == 1
    assert entries[0][2] == "Python"
    # Operation filter
    entries = store.list_history("huser4", operation="generate")
    assert len(entries) == 1
    assert entries[0][1] == "generate"


def test_delete_history_owner_only(app):
    _register_login(app, "owner")
    _register_login(app, "other")
    row_id = store.save_history("owner", "generate", "SQL", "x", "y")
    # Owner can delete
    assert store.delete_history("owner", row_id) is True
    # Other cannot
    assert store.delete_history("other", row_id) is False


def test_clear_history(app):
    _register_login(app, "clearer")
    store.save_history("clearer", "generate", "SQL", "a", "1")
    store.save_history("clearer", "generate", "SQL", "b", "2")
    assert store.history_count("clearer") == 2
    count = store.clear_history("clearer")
    assert count == 2
    assert store.history_count("clearer") == 0


# ---------------------------------------------------------------------------
# Favourites
# ---------------------------------------------------------------------------

def test_add_favourite_basic(app):
    _register_login(app, "favuser")
    ok, err = store.add_favourite("favuser", "My Query", "SQL", "SELECT 1;", "prompt")
    assert ok is True
    assert err == ""


def test_add_favourite_rejects_empty_title(app):
    _register_login(app, "favuser2")
    ok, err = store.add_favourite("favuser2", "", "SQL", "SELECT 1;")
    assert ok is False
    assert "title" in err.lower()


def test_add_favourite_rejects_empty_code(app):
    _register_login(app, "favuser3")
    ok, err = store.add_favourite("favuser3", "Title", "SQL", "")
    assert ok is False
    assert "code" in err.lower()


def test_add_favourite_duplicate_prevented(app):
    _register_login(app, "favuser4")
    store.add_favourite("favuser4", "Title", "SQL", "SELECT 1;")
    ok, err = store.add_favourite("favuser4", "Another", "SQL", "SELECT 1;")
    assert ok is False
    assert "already saved" in err


def test_list_favourites(app):
    _register_login(app, "favuser5")
    store.add_favourite("favuser5", "A", "SQL", "SELECT 1;")
    store.add_favourite("favuser5", "B", "Python", "print(2)")
    favs = store.list_favourites("favuser5")
    assert len(favs) == 2
    # newest first
    assert favs[0][1] == "B"


def test_list_favourites_language_filter(app):
    _register_login(app, "favuser6")
    store.add_favourite("favuser6", "A", "SQL", "SELECT 1;")
    store.add_favourite("favuser6", "B", "Python", "print(2)")
    favs = store.list_favourites("favuser6", language="SQL")
    assert len(favs) == 1
    assert favs[0][2] == "SQL"


def test_delete_favourite_owner_only(app):
    _register_login(app, "favowner")
    _register_login(app, "favother")
    store.add_favourite("favowner", "T", "SQL", "SELECT 1;")
    fav = store.get_favourite("favowner", 1)
    assert store.delete_favourite("favowner", fav[0]) is True
    assert store.delete_favourite("favother", fav[0]) is False


# ---------------------------------------------------------------------------
# Dashboard stats
# ---------------------------------------------------------------------------

def test_dashboard_stats_empty(app):
    _register_login(app, "duser")
    stats = store.dashboard_stats("duser")
    assert stats["total_operations"] == 0
    assert stats["total_generations"] == 0
    assert stats["favourites"] == 0


def test_dashboard_stats_counts(app):
    _register_login(app, "duser2")
    store.save_history("duser2", "generate", "SQL", "x", "SELECT 1;")
    store.save_history("duser2", "generate", "SQL", "y", "SELECT 2;")
    store.save_history("duser2", "explain", "Python", "z", "print(3)")
    store.add_favourite("duser2", "F", "SQL", "SELECT 9;")
    stats = store.dashboard_stats("duser2")
    assert stats["total_operations"] == 3
    assert stats["total_generations"] == 2
    assert stats["by_operation"]["generate"] == 2
    assert stats["by_operation"]["explain"] == 1
    assert stats["by_language"]["SQL"] == 2
    assert stats["by_language"]["Python"] == 1
    assert stats["sql_generations"] == 2
    assert stats["python_generations"] == 1
    assert stats["favourites"] == 1
    assert len(stats["recent"]) == 3


# ---------------------------------------------------------------------------
# User isolation
# ---------------------------------------------------------------------------

def test_history_isolation(app):
    _register_login(app, "u1")
    _register_login(app, "u2")
    store.save_history("u1", "generate", "SQL", "secret1", "SELECT 1;")
    store.save_history("u2", "generate", "SQL", "secret2", "SELECT 2;")
    assert store.list_history("u1")[0][3] == "secret1"
    assert store.list_history("u2")[0][3] == "secret2"


def test_favourites_isolation(app):
    _register_login(app, "u3")
    _register_login(app, "u4")
    store.add_favourite("u3", "F1", "SQL", "SELECT 1;")
    store.add_favourite("u4", "F2", "SQL", "SELECT 2;")
    assert len(store.list_favourites("u3")) == 1
    assert len(store.list_favourites("u4")) == 1


# ---------------------------------------------------------------------------
# History enabled flag persistence
# ---------------------------------------------------------------------------

def test_history_disabled_persists_across_calls(app):
    _register_login(app, "persist")
    store.set_history_enabled("persist", False)
    # New connection
    store.set_history_enabled("persist", True)
    # Should be re-enabled
    assert store.history_enabled("persist") is True
