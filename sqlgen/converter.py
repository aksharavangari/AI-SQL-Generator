"""SQL dialect conversion using sqlglot (syntax-level)."""

from __future__ import annotations

from dataclasses import dataclass, field

import sqlglot

from .validator import DIALECT_MAP


@dataclass
class ConversionResult:
    ok: bool
    source: str
    target: str
    original: str
    converted: str = ""
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def convert_sql(sql: str, source_language: str, target_language: str) -> ConversionResult:
    src = DIALECT_MAP.get(source_language)
    tgt = DIALECT_MAP.get(target_language)
    if source_language == target_language:
        return ConversionResult(False, source_language, target_language, sql, errors=["Source and target dialects are the same."])
    if not (sql or "").strip():
        return ConversionResult(False, source_language, target_language, sql, errors=["SQL is empty."])
    warnings: list[str] = []
    errors: list[str] = []
    try:
        statements = [s for s in sqlglot.parse(sql, read=src) if s is not None]
    except Exception as e:
        return ConversionResult(False, source_language, target_language, sql, errors=[f"Could not parse source SQL: {str(e).splitlines()[0][:300]}"])

    if not statements:
        return ConversionResult(False, source_language, target_language, sql, errors=["No SQL statements found."])

    converted_parts = []
    for stmt in statements:
        try:
            converted_parts.append(stmt.sql(dialect=tgt, pretty=True))
        except Exception as e:
            errors.append(f"Conversion error: {str(e).splitlines()[0][:300]}")
            try:
                converted_parts.append(stmt.sql(pretty=True))
                warnings.append("Fallback formatting used for one statement; review manually.")
            except Exception:
                pass

    # Heuristic warnings
    upper = sql.upper()
    if source_language == "Microsoft SQL Server (T-SQL)" and "TOP " in upper and target_language != "Microsoft SQL Server (T-SQL)":
        warnings.append("TOP was converted; verify row-limiting semantics.")
    if "NVARCHAR" in upper or "GETDATE" in upper or "ISNULL" in upper:
        warnings.append("Dialect-specific functions/types detected; verify converted equivalents.")
    if target_language == "SQLite":
        warnings.append("SQLite has limited ALTER/TYPE support; review schema changes manually.")
    if len(statements) > 1:
        warnings.append(f"Converted {len(statements)} statements; review each statement.")

    ok = len(errors) == 0 and len(converted_parts) > 0
    return ConversionResult(
        ok=ok,
        source=source_language,
        target=target_language,
        original=sql,
        converted=";\n\n".join(converted_parts),
        warnings=warnings,
        errors=errors,
    )
