"""Code comparison utilities (no execution)."""

from __future__ import annotations

import difflib


def unified_diff(original: str, modified: str, from_name: str = "original", to_name: str = "modified") -> str:
    orig_lines = (original or "").splitlines(keepends=True)
    mod_lines = (modified or "").splitlines(keepends=True)
    diff = difflib.unified_diff(orig_lines, mod_lines, fromfile=from_name, tofile=to_name)
    return "".join(diff) or "No differences found."


def html_side_by_side(original: str, modified: str) -> str:
    """Return HTML for side-by-side diff (escaped by HtmlDiff)."""
    orig_lines = (original or "").splitlines()
    mod_lines = (modified or "").splitlines()
    differ = difflib.HtmlDiff(wrapcolumn=80)
    return differ.make_table(orig_lines, mod_lines, fromdesc="Original", todesc="Modified", context=True, numlines=3)


def diff_stats(original: str, modified: str) -> dict:
    orig_lines = (original or "").splitlines()
    mod_lines = (modified or "").splitlines()
    sm = difflib.SequenceMatcher(a=orig_lines, b=mod_lines)
    added = removed = changed = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "insert":
            added += (j2 - j1)
        elif tag == "delete":
            removed += (i2 - i1)
        elif tag == "replace":
            changed += max(i2 - i1, j2 - j1)
    return {"added": added, "removed": removed, "changed": changed, "equal": sm.ratio()}
