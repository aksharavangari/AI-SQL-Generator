"""Simple ER diagram renderer from parsed schema (SVG, no external deps)."""

from __future__ import annotations

import html
import re


def _esc(s: str) -> str:
    return html.escape(s or "")


_CREATE_TABLE_RE = re.compile(
    r"create\s+table\s+(?:if\s+not\s+exists\s+)?"
    r"([A-Za-z_][\w$.]*(?:\.[A-Za-z_][\w$.]*)?)",
    re.IGNORECASE,
)
_FK_RE = re.compile(r"\bREFERENCES\s+([A-Za-z_][\w$.]*)", re.IGNORECASE)


def _balanced_block(text, open_index):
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


def _split_defs(block: str):
    parts = []
    depth = 0
    current = ""
    for ch in block + ",":
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            if current.strip():
                parts.append(current.strip())
            current = ""
        else:
            current += ch
    return parts


def parse_schema(schema_text: str):
    tables = []
    if not schema_text:
        return {"tables": tables}
    for match in _CREATE_TABLE_RE.finditer(schema_text):
        name = match.group(1)
        open_paren = schema_text.find("(", match.end())
        cols = []
        if open_paren != -1:
            block = _balanced_block(schema_text, open_paren)
            for d in _split_defs(block):
                upper = d.upper()
                if upper.startswith(("PRIMARY KEY", "FOREIGN KEY", "CONSTRAINT", "UNIQUE", "CHECK", "INDEX")):
                    # table-level FK
                    if "FOREIGN KEY" in upper:
                        m = _FK_RE.search(d)
                        if m:
                            # best effort: can't map column reliably; ignore
                            pass
                    continue
                tokens = d.split()
                if not tokens:
                    continue
                col_name = tokens[0].strip('"`[]')
                col_type = tokens[1].strip(",") if len(tokens) > 1 else ""
                pk = "PRIMARY KEY" in upper
                ref = None
                m = _FK_RE.search(d)
                if m:
                    ref = m.group(1).split(".")[-1]
                cols.append({"name": col_name, "type": col_type, "primary_key": pk, "references": ref})
        tables.append({"name": name.split(".")[-1], "columns": cols})
    return {"tables": tables}


def render_er_svg(schema_text: str) -> str:
    parsed = parse_schema(schema_text or "")
    tables = parsed.get("tables", [])
    if not tables:
        return ""
    col_w = 280
    row_h = 24
    pad = 20
    x = pad
    y = pad
    positions = {}
    max_h = 0
    for t in tables:
        cols = t.get("columns", [])
        h = 44 + max(len(cols), 1) * row_h
        positions[t["name"]] = {"x": x, "y": y, "w": col_w, "h": h, "cols": cols}
        x += col_w + 80
        max_h = max(max_h, h)
        if x > 1200:
            x = pad
            y += max_h + 60
            max_h = 0
    total_w = max((p["x"] + p["w"] for p in positions.values()), default=400) + pad
    total_h = max((p["y"] + p["h"] for p in positions.values()), default=200) + pad

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}" role="img" aria-label="ER diagram">',
        '<style>text{font-family:Inter,Arial,sans-serif;font-size:12px;fill:#1e293b}.title{font-weight:700;font-size:13px;fill:#0f172a}.pk{fill:#b45309;font-size:10px;font-weight:700}.fk{fill:#2563eb;font-size:10px;font-weight:700}.type{fill:#64748b;font-size:11px}</style>',
        f'<rect x="0" y="0" width="{total_w}" height="{total_h}" fill="#f8fafc" rx="12"/>',
        '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L6,3 z" fill="#94a3b8"/></marker></defs>',
    ]

    # relationship lines
    for t in tables:
        src = positions.get(t["name"])
        if not src:
            continue
        for c in t.get("columns", []):
            ref = c.get("references")
            if ref and ref in positions:
                dst = positions[ref]
                x1 = src["x"] + src["w"]
                y1 = src["y"] + 30
                x2 = dst["x"]
                y2 = dst["y"] + 30
                parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#94a3b8" stroke-width="1.5" marker-end="url(#arrow)"/>')

    for t in tables:
        p = positions[t["name"]]
        cols = p["cols"]
        parts.append(f'<rect x="{p["x"]}" y="{p["y"]}" width="{p["w"]}" height="{p["h"]}" rx="10" fill="#ffffff" stroke="#cbd5e1"/>')
        parts.append(f'<rect x="{p["x"]}" y="{p["y"]}" width="{p["w"]}" height="36" rx="10" fill="#eff6ff" stroke="#cbd5e1"/>')
        parts.append(f'<text class="title" x="{p["x"]+12}" y="{p["y"]+23}">{_esc(t["name"])}</text>')
        yy = p["y"] + 56
        if not cols:
            parts.append(f'<text x="{p["x"]+12}" y="{yy}" fill="#64748b">(no columns detected)</text>')
        for c in cols:
            name = _esc(c.get("name", ""))
            dtype = _esc(c.get("type", ""))
            xoff = p["x"] + 12
            if c.get("primary_key"):
                parts.append(f'<text class="pk" x="{xoff}" y="{yy}">PK</text>')
                xoff += 24
            if c.get("references"):
                parts.append(f'<text class="fk" x="{xoff}" y="{yy}">FK</text>')
                xoff += 24
            parts.append(f'<text x="{xoff}" y="{yy}">{name}</text>')
            if dtype:
                parts.append(f'<text class="type" x="{p["x"]+p["w"]-12}" y="{yy}" text-anchor="end">{dtype}</text>')
            yy += row_h
    parts.append('</svg>')
    return "".join(parts)
