"""Static code validation and SQL safety analysis.

No code is executed. SQL validation is syntax-level (sqlglot) and may not
catch every dialect/runtime issue. Safety analysis is advisory only.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

import sqlglot
from sqlglot import exp


DIALECT_MAP = {
    "SQL": None,
    "Microsoft SQL Server (T-SQL)": "tsql",
    "MySQL": "mysql",
    "PostgreSQL": "postgres",
    "SQLite": "sqlite",
}


@dataclass
class Issue:
    level: str  # error|warning|info
    message: str
    line: int | None = None
    column: int | None = None
    code: str = ""


@dataclass
class ValidationResult:
    ok: bool
    dialect: str
    issues: list[Issue] = field(default_factory=list)
    normalized: str = ""
    statement_count: int = 0


@dataclass
class SafetyFinding:
    severity: str  # high|medium|low|info
    message: str
    statement: str = ""
    recommendation: str = ""


@dataclass
class SafetyReport:
    dialect: str
    findings: list[SafetyFinding] = field(default_factory=list)
    statement_count: int = 0

    @property
    def safe(self) -> bool:
        return not any(f.severity in {"high", "medium"} for f in self.findings)


def _sqlglot_dialect(language: str) -> str | None:
    return DIALECT_MAP.get(language, None)


def validate_python(code: str) -> ValidationResult:
    issues: list[Issue] = []
    try:
        ast.parse(code)
    except SyntaxError as e:
        issues.append(Issue(
            level="error",
            message=e.msg or "Invalid Python syntax.",
            line=e.lineno,
            column=e.offset,
            code="PY-SYNTAX",
        ))
        return ValidationResult(ok=False, dialect="Python", issues=issues, statement_count=0)
    # Basic static warnings (no execution)
    try:
        tree = ast.parse(code)
        if not tree.body:
            issues.append(Issue("warning", "Code is empty.", code="PY-EMPTY"))
        has_danger = any(isinstance(n, (ast.Exec, ast.Global)) for n in ast.walk(tree))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = ""
                if isinstance(node.func, ast.Name):
                    name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    name = node.func.attr
                if name in {"eval", "exec", "compile", "__import__"}:
                    issues.append(Issue("warning", f"Use of '{name}()' can be dangerous.", line=getattr(node, "lineno", None), code="PY-DANGEROUS"))
    except Exception:
        pass
    return ValidationResult(ok=not any(i.level == "error" for i in issues), dialect="Python", issues=issues, statement_count=1 if code.strip() else 0)


def validate_sql(code: str, language: str) -> ValidationResult:
    dialect = _sqlglot_dialect(language)
    issues: list[Issue] = []
    statements = []
    try:
        statements = [s for s in sqlglot.parse(code, read=dialect) if s is not None]
    except Exception as e:
        msg = str(e).splitlines()[0][:300]
        issues.append(Issue("error", f"SQL syntax/parse error: {msg}", code="SQL-PARSE"))
        return ValidationResult(ok=False, dialect=language, issues=issues, statement_count=0)

    if not statements:
        issues.append(Issue("warning", "No SQL statement found.", code="SQL-EMPTY"))
        return ValidationResult(ok=False, dialect=language, issues=issues, statement_count=0)

    normalized_parts = []
    for i, stmt in enumerate(statements, start=1):
        try:
            normalized_parts.append(stmt.sql(dialect=dialect, pretty=True))
        except Exception:
            normalized_parts.append(stmt.sql(pretty=True))
    # Warn for non-read statements in validation context
    for stmt in statements:
        if isinstance(stmt, (exp.Drop, exp.Alter, exp.Create, exp.Insert, exp.Update, exp.Delete, exp.Merge)):
            issues.append(Issue("info", f"Statement type detected: {stmt.key.upper()}. Review before running.", code="SQL-STATEMENT-TYPE"))

    return ValidationResult(
        ok=not any(i.level == "error" for i in issues),
        dialect=language,
        issues=issues,
        normalized=";\n\n".join(normalized_parts),
        statement_count=len(statements),
    )


def validate_code(code: str, language: str) -> ValidationResult:
    if not (code or "").strip():
        return ValidationResult(ok=False, dialect=language, issues=[Issue("error", "Code is empty.", code="EMPTY")])
    if language == "Python":
        return validate_python(code)
    return validate_sql(code, language)


def analyze_sql_safety(code: str, language: str) -> SafetyReport:
    dialect = _sqlglot_dialect(language)
    findings: list[SafetyFinding] = []
    try:
        statements = [s for s in sqlglot.parse(code, read=dialect) if s is not None]
    except Exception as e:
        return SafetyReport(dialect=language, findings=[SafetyFinding("medium", f"Could not parse SQL for safety analysis: {str(e).splitlines()[0][:200]}", recommendation="Fix syntax before safety review.")])

    if not statements:
        return SafetyReport(dialect=language, findings=[SafetyFinding("info", "No SQL statements detected.")])

    for stmt in statements:
        sql_text = stmt.sql(dialect=dialect)
        key = stmt.key.upper() if hasattr(stmt, "key") else type(stmt).__name__.upper()
        if isinstance(stmt, exp.Drop):
            findings.append(SafetyFinding("high", "DROP statement can permanently remove database objects.", sql_text, "Confirm target object and have backups/migration plan."))
        elif isinstance(stmt, exp.TruncateTable):
            findings.append(SafetyFinding("high", "TRUNCATE removes all rows from a table.", sql_text, "Confirm table and environment; prefer transaction/backup where supported."))
        elif isinstance(stmt, exp.Delete):
            where = stmt.args.get("where")
            if where is None:
                findings.append(SafetyFinding("high", "DELETE without WHERE will remove all rows.", sql_text, "Add a WHERE clause or use a safer scoped condition."))
            else:
                findings.append(SafetyFinding("medium", "DELETE modifies/removes data.", sql_text, "Verify WHERE clause and test on non-production data first."))
        elif isinstance(stmt, exp.Update):
            where = stmt.args.get("where")
            if where is None:
                findings.append(SafetyFinding("high", "UPDATE without WHERE will modify every row.", sql_text, "Add a WHERE clause limiting affected rows."))
            else:
                findings.append(SafetyFinding("medium", "UPDATE modifies existing data.", sql_text, "Verify WHERE clause and affected rows before running."))
        elif isinstance(stmt, exp.Alter):
            findings.append(SafetyFinding("medium", "ALTER changes schema and may be destructive or locking.", sql_text, "Review migration impact and backup first."))
        elif isinstance(stmt, exp.Insert):
            findings.append(SafetyFinding("low", "INSERT adds data.", sql_text, "Verify target columns/values."))
        elif isinstance(stmt, exp.Command):
            findings.append(SafetyFinding("medium", f"Command statement detected ({key}).", sql_text, "Review command impact before running."))
        elif isinstance(stmt, exp.Select):
            findings.append(SafetyFinding("info", "SELECT is read-only (advisory; check functions/permissions in your DB).", sql_text, "Review for sensitive data exposure."))
        else:
            findings.append(SafetyFinding("info", f"Statement type: {key}.", sql_text, "Review before running."))

    if len(statements) > 1:
        findings.append(SafetyFinding("info", f"Multiple statements detected ({len(statements)}).", recommendation="Review each statement separately; avoid running unreviewed batches."))

    return SafetyReport(dialect=language, findings=findings, statement_count=len(statements))
