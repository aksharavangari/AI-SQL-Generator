"""Input validation and schema analysis.

* validate_schema_input / validate_code_input — size and shape checks that
  run BEFORE any API call (fail fast, no quota consumed).
* parse_schema_* / find_schema_mismatches — a deliberately conservative
  static analysis of pasted DDL plus generated SQL. It reports *potential*
  mismatches only; it never blocks output and never claims certainty.

Limitations (documented in the README): table references in comma lists
are only partially covered, and unqualified column names cannot be
attributed to a table with certainty, so only `alias.column` references
are checked.
"""

import re

from . import config

_CREATE_TABLE_RE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)",
    re.IGNORECASE,
)
_REFERENCES_RE = re.compile(
    r"FOREIGN\s+KEY\s*\([^)]*\)\s*REFERENCES\s+([A-Za-z_][A-Za-z0-9_]*)"
    r"|REFERENCES\s+([A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)
# FROM/JOIN/UPDATE/INTO/DELETE ... <identifier>
_TABLE_REF_RE = re.compile(
    r"\b(?:FROM|JOIN|UPDATE|INTO|DELETE\s+FROM)\s+"
    r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)",
    re.IGNORECASE,
)
_CTE_RE = re.compile(
    r"\bWITH\s+(?:RECURSIVE\s+)?([A-Za-z_][A-Za-z0-9_]*)\s+AS\s*\("
    r"|,\s*([A-Za-z_][A-Za-z0-9_]*)\s+AS\s*\(",
    re.IGNORECASE,
)
# alias.column references (two identifiers separated by a dot)
_QUALIFIED_COL_RE = re.compile(
    r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b"
)
# FROM/JOIN <table> <alias>
_FROM_ALIAS_RE = re.compile(
    r"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)"
    r"(?:\s+(?:AS\s+)?([A-Za-z_][A-Za-z0-9_]*))?",
    re.IGNORECASE,
)
_CONSTRAINT_KEYWORDS = {
    "primary", "foreign", "unique", "check", "constraint", "index", "key",
    "not", "null", "default", "references", "autoincrement", "collate",
    "generated", "always", "as", "stored", "virtual", "on", "delete", "update",
    "cascade", "restrict", "set", "deferrable", "initially", "deferred",
}


# ---------------------------------------------------------------------------
# Input validation (runs before any API call).
# ---------------------------------------------------------------------------

def validate_schema_input(text):
    """Error message for pasted schema input, or None when acceptable.

    Schema input is optional: empty input is always acceptable. Non-empty
    input must contain at least one CREATE TABLE statement so the model is
    not fed something that is not DDL.
    """
    if text is None or not text.strip():
        return None
    if len(text) > config.schema_max_input_chars():
        return (f"Schema input is {len(text)} characters; the limit is "
                f"{config.schema_max_input_chars()}. Shorten it and try again.")
    if not _CREATE_TABLE_RE.search(text):
        return ("Schema input must contain at least one CREATE TABLE "
                "statement (paste DDL, not a connection string).")
    return None


def validate_code_input(text, label="Code"):
    """Error message for code submitted to explain/debug/optimize, or None."""
    if not text or not text.strip():
        return f"Please paste the {label.lower()} you want to work with."
    if len(text) > config.code_max_input_chars():
        return (f"{label} input is {len(text)} characters; the limit is "
                f"{config.code_max_input_chars()}. Shorten it and try again.")
    return None


# ---------------------------------------------------------------------------
# Schema parsing.
# ---------------------------------------------------------------------------

def _balanced_block(text, open_index):
    """Return the substring of the parenthesised block starting at
    open_index (the '(' position), or '' when unbalanced."""
    depth = 0
    for i in range(open_index, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[open_index + 1:i]
    return ""


def parse_schema_tables(schema):
    """Parse DDL into {table_name: [column, ...]}.

    Deliberately simple: first-level commas separate column definitions,
    the first token of each definition is the column name, constraint
    keywords are skipped. Good enough for mismatch warnings, which are
    advisory by design.
    """
    tables = {}
    if not schema:
        return tables
    for match in _CREATE_TABLE_RE.finditer(schema):
        name = match.group(1)
        open_paren = schema.find("(", match.end())
        if open_paren == -1:
            tables.setdefault(name, [])
            continue
        block = _balanced_block(schema, open_paren)
        columns = []
        depth = 0
        current = ""
        for ch in block + ",":
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if ch == "," and depth == 0:
                definition = current.strip()
                if definition:
                    first = re.split(r"\s+|[(:]", definition, maxsplit=1)[0].strip('"`[]')
                    if first and first.casefold() not in _CONSTRAINT_KEYWORDS:
                        columns.append(first)
                current = ""
            else:
                current += ch
        tables[name] = columns
    return tables


def parse_foreign_keys(schema):
    """Return [(column_hint, referenced_table)] from FOREIGN KEY clauses."""
    found = []
    if not schema:
        return found
    for match in _REFERENCES_RE.finditer(schema):
        table = match.group(1) or match.group(2)
        if table:
            found.append(table)
    # Unique, preserve order.
    seen = set()
    unique = []
    for table in found:
        key = table.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(table)
    return unique


def parse_sample_schema_name(schema):
    """Names of CREATE TABLE statements (for the Schema Assistant preview)."""
    return list(parse_schema_tables(schema).keys())


# ---------------------------------------------------------------------------
# Mismatch analysis (generated code vs supplied schema).
# ---------------------------------------------------------------------------

def _base_name(identifier):
    """'public.orders' -> 'orders'."""
    return identifier.rsplit(".", 1)[-1]


def find_schema_mismatches(code, schema):
    """Potential mismatches between code and schema.

    Returns a dict:
        unknown_tables:  table names referenced but not created in schema
        unknown_columns: [(alias.column, table, available_columns)]
        known_tables:    tables found in the schema (context for the UI)

    An empty schema yields empty results (nothing to compare against).
    """
    result = {"unknown_tables": [], "unknown_columns": [], "known_tables": []}
    if not code or not schema or not schema.strip():
        return result
    tables = parse_schema_tables(schema)
    if not tables:
        return result
    known = {name.casefold(): name for name in tables}
    # Unqualified column names can belong to any table; only alias.column
    # references are checked (see module docstring for the limitation).
    columns_by_table = {
        name.casefold(): {c.casefold() for c in cols}
        for name, cols in tables.items()
    }

    # CTE names are legitimate "tables" inside the query.
    ctes = set()
    for match in _CTE_RE.finditer(code):
        ctes.add((match.group(1) or match.group(2)).casefold())

    referenced = []
    for match in _TABLE_REF_RE.finditer(code):
        name = match.group(1)
        base = _base_name(name).casefold()
        if base in ctes or base in ("select", "values", "lateral"):
            continue
        if name.casefold() not in referenced and name.casefold() not in known \
                and base not in known:
            referenced.append(name.casefold())
    result["unknown_tables"] = referenced

    # alias -> table mapping for qualified column checks.
    alias_map = {}
    for match in _FROM_ALIAS_RE.finditer(code):
        table = match.group(1)
        alias = match.group(2)
        base = _base_name(table).casefold()
        if base in known:
            if alias and alias.casefold() not in (
                "on", "where", "group", "order", "having", "join", "inner",
                "left", "right", "full", "cross", "using", "set", "values",
            ):
                alias_map[alias.casefold()] = base
            else:
                alias_map[base] = base

    unknown_columns = []
    seen_cols = set()
    for match in _QUALIFIED_COL_RE.finditer(code):
        alias, column = match.group(1), match.group(2)
        alias_l = alias.casefold()
        if alias_l not in alias_map:
            continue  # schema-qualified name (public.orders) or unknown alias
        table_key = alias_map[alias_l]
        available = columns_by_table.get(table_key, set())
        if available and column.casefold() not in available:
            entry = (f"{alias}.{column}", known[table_key], sorted(available))
            if entry[0].casefold() not in seen_cols:
                seen_cols.add(entry[0].casefold())
                unknown_columns.append(entry)
    result["unknown_columns"] = unknown_columns
    result["known_tables"] = sorted(known.values())
    return result
