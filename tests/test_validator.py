from sqlgen.validator import validate_python, validate_sql, analyze_sql_safety
from sqlgen.converter import convert_sql
from sqlgen.diffutil import unified_diff, diff_stats


def test_validate_python_ok():
    res = validate_python("def f(x):\n    return x + 1\n")
    assert res.ok
    assert res.issues == []


def test_validate_python_syntax_error():
    res = validate_python("def f(:\n    pass")
    assert not res.ok
    assert any(i.level == "error" for i in res.issues)
    assert any(i.line for i in res.issues)


def test_validate_sql_ok():
    res = validate_sql("SELECT id, name FROM users WHERE id = 1;", "SQL")
    assert res.ok
    assert res.statement_count == 1


def test_validate_sql_syntax_error():
    res = validate_sql("SELECT FROM WHERE;", "SQL")
    assert not res.ok


def test_safety_delete_without_where():
    report = analyze_sql_safety("DELETE FROM users;", "SQL")
    assert any(f.severity == "high" and "without WHERE" in f.message for f in report.findings)


def test_safety_update_without_where():
    report = analyze_sql_safety("UPDATE users SET name='x';", "SQL")
    assert any(f.severity == "high" and "without WHERE" in f.message for f in report.findings)


def test_safety_select_info():
    report = analyze_sql_safety("SELECT * FROM users;", "SQL")
    assert any(f.severity == "info" for f in report.findings)


def test_convert_sql_basic():
    res = convert_sql("SELECT * FROM users LIMIT 10;", "MySQL", "PostgreSQL")
    assert res.ok
    assert "LIMIT" in res.converted.upper()


def test_convert_sql_same_dialect():
    res = convert_sql("SELECT 1;", "SQL", "SQL")
    assert not res.ok


def test_diff_util():
    d = unified_diff("a\nb\n", "a\nc\n")
    assert "-b" in d
    assert "+c" in d
    stats = diff_stats("a\nb", "a\nc")
    assert stats["changed"] >= 1
