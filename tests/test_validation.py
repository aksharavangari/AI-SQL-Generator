"""Validation module tests: schema parsing, input validation, mismatch detection."""

import pytest

from sqlgen import validation


# ---------------------------------------------------------------------------
# Schema input validation
# ---------------------------------------------------------------------------

def test_validate_schema_input_accepts_empty():
    assert validation.validate_schema_input("") is None
    assert validation.validate_schema_input("  ") is None
    assert validation.validate_schema_input(None) is None


def test_validate_schema_input_rejects_too_long(monkeypatch):
    monkeypatch.setenv("SCHEMA_MAX_INPUT_CHARS", "10")
    long_text = "x" * 11
    err = validation.validate_schema_input(long_text)
    assert err is not None
    assert "11 characters" in err
    assert "limit is 10" in err


def test_validate_schema_input_requires_create_table():
    err = validation.validate_schema_input("not DDL")
    assert err is not None
    assert "CREATE TABLE" in err


def test_validate_schema_input_accepts_valid_ddl():
    ddl = "CREATE TABLE t (id INTEGER PRIMARY KEY);"
    assert validation.validate_schema_input(ddl) is None


# ---------------------------------------------------------------------------
# Code input validation
# ---------------------------------------------------------------------------

def test_validate_code_input_rejects_empty():
    err = validation.validate_code_input("")
    assert err is not None
    assert "paste the code" in err.lower()


def test_validate_code_input_rejects_too_long(monkeypatch):
    monkeypatch.setenv("CODE_MAX_INPUT_CHARS", "5")
    err = validation.validate_code_input("abcdef", label="Query")
    assert err is not None
    assert "6 characters" in err
    assert "limit is 5" in err


def test_validate_code_input_accepts_valid():
    assert validation.validate_code_input("SELECT 1;") is None


# ---------------------------------------------------------------------------
# Schema parsing
# ---------------------------------------------------------------------------

def test_parse_schema_tables_single():
    ddl = "CREATE TABLE users (id INTEGER, name TEXT);"
    tables = validation.parse_schema_tables(ddl)
    assert "users" in tables
    assert "id" in tables["users"]
    assert "name" in tables["users"]


def test_parse_schema_tables_multiple():
    ddl = (
        "CREATE TABLE users (id INTEGER, name TEXT);\n"
        "CREATE TABLE orders (id INTEGER, user_id INTEGER);"
    )
    tables = validation.parse_schema_tables(ddl)
    assert set(tables.keys()) == {"users", "orders"}


def test_parse_schema_tables_skips_constraints():
    ddl = (
        "CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT NOT NULL, "
        "FOREIGN KEY (id) REFERENCES other(id));"
    )
    tables = validation.parse_schema_tables(ddl)
    assert "id" in tables["t"]
    assert "name" in tables["t"]
    # constraint keywords filtered out
    assert "primary" not in [c.casefold() for c in tables["t"]]


def test_parse_schema_tables_with_schema_prefix():
    ddl = "CREATE TABLE public.users (id INTEGER);"
    tables = validation.parse_schema_tables(ddl)
    assert "users" in tables or "public.users" in tables


def test_parse_foreign_keys():
    ddl = (
        "CREATE TABLE orders (id INTEGER, user_id INTEGER, "
        "FOREIGN KEY (user_id) REFERENCES users(id));"
    )
    refs = validation.parse_foreign_keys(ddl)
    assert "users" in refs


def test_parse_sample_schema_name():
    ddl = "CREATE TABLE a (x INTEGER); CREATE TABLE b (y INTEGER);"
    names = validation.parse_sample_schema_name(ddl)
    assert set(names) == {"a", "b"}


# ---------------------------------------------------------------------------
# Mismatch detection
# ---------------------------------------------------------------------------

def test_find_schema_mismatches_empty_schema():
    result = validation.find_schema_mismatches("SELECT * FROM t", "")
    assert result == {"unknown_tables": [], "unknown_columns": [], "known_tables": []}


def test_find_schema_mismatches_unknown_table():
    schema = "CREATE TABLE users (id INTEGER);"
    code = "SELECT * FROM customers;"
    result = validation.find_schema_mismatches(code, schema)
    assert "customers" in result["unknown_tables"]


def test_find_schema_mismatches_known_table():
    schema = "CREATE TABLE users (id INTEGER, name TEXT);"
    code = "SELECT * FROM users;"
    result = validation.find_schema_mismatches(code, schema)
    assert "users" not in result["unknown_tables"]
    assert "users" in result["known_tables"]


def test_find_schema_mismatches_qualified_column_unknown():
    schema = "CREATE TABLE users (id INTEGER, full_name TEXT);"
    code = "SELECT u.email FROM users u;"
    result = validation.find_schema_mismatches(code, schema)
    # email not in schema
    assert any("email" in ref for ref, _, _ in result["unknown_columns"])


def test_find_schema_mismatches_qualified_column_known():
    schema = "CREATE TABLE users (id INTEGER, full_name TEXT);"
    code = "SELECT u.full_name FROM users u;"
    result = validation.find_schema_mismatches(code, schema)
    assert not any("full_name" in ref for ref, _, _ in result["unknown_columns"])


def test_find_schema_mismatches_cte_not_flagged():
    schema = "CREATE TABLE users (id INTEGER);"
    code = "WITH latest AS (SELECT id FROM users) SELECT * FROM latest;"
    result = validation.find_schema_mismatches(code, schema)
    # CTE name 'latest' should not be flagged as unknown table
    assert "latest" not in result["unknown_tables"]


def test_find_schema_mismatches_schema_qualified_table():
    schema = "CREATE TABLE public.users (id INTEGER);"
    code = "SELECT * FROM public.users;"
    result = validation.find_schema_mismatches(code, schema)
    # public.users base name 'users' should be recognized
    assert "public.users" not in result["unknown_tables"] or \
           "users" in result["known_tables"]


# ---------------------------------------------------------------------------
# Examples
# ---------------------------------------------------------------------------

def test_examples_structure():
    from sqlgen.examples import EXAMPLES, DIALECTS, HIGHLIGHT_LANGUAGE
    assert "SQL" in EXAMPLES
    assert "Microsoft SQL Server (T-SQL)" in EXAMPLES
    assert "MySQL" in EXAMPLES
    assert "PostgreSQL" in EXAMPLES
    assert "SQLite" in EXAMPLES
    assert "Python" in EXAMPLES
    assert len(DIALECTS) == 6
    for d in DIALECTS:
        assert d in HIGHLIGHT_LANGUAGE
