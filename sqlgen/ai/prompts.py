"""Prompt builders — one dedicated builder per AI operation.

Every builder pins down the exact output contract so responses can be
validated (fences stripped, emptiness detected) and so no operation can
accidentally leak another operation's instructions.
"""

# Shared output contract. Models occasionally wrap output in Markdown
# fences despite instructions; ai.client.clean_response strips them too.
_NO_FENCES = "Return just the result, without Markdown fences."

_ASSUMPTIONS = (
    "State your assumptions explicitly before any recommendation. "
    "Never claim a measured speed-up or benchmark result: you are doing "
    "static analysis only, and improvements must be presented as "
    "suggestions that require verification."
)


def build_prompt(language, description):
    """Backward-compatible generate prompt (no schema).

    Kept byte-identical to the Phase 1/2 format that existing tests and
    callers rely on.
    """
    return (
        f"Write {language} code for the following request. "
        "Return just the code, without Markdown fences.\n\n" + description
    )


def build_generate_prompt(language, description, schema=None):
    """Generate: dialect + request, optionally grounded in a schema."""
    if not schema or not schema.strip():
        return build_prompt(language, description)
    return (
        f"Write {language} code for the following request. "
        "Return just the code, without Markdown fences.\n\n"
        "Use ONLY the tables and columns defined in this schema. "
        "If the request cannot be satisfied with them, say so briefly "
        "before the code.\n\n"
        "Database schema:\n" + schema.strip() + "\n\n" + description
    )


def build_explain_prompt(code, language, style="beginner"):
    """Explain: beginner-friendly or technical walkthrough of code."""
    if style == "technical":
        audience = (
            "Write a technical reference-style explanation aimed at "
            "experienced developers: complexity, edge cases, dialect "
            "specifics and failure modes."
        )
    else:
        audience = (
            "Write a beginner-friendly explanation: define unfamiliar "
            "terms, walk through the logic step by step and explain what "
            "each important line, function and clause does."
        )
    return (
        f"Explain the following {language} code. " + audience + " "
        "Use short Markdown sections; call out the important lines, "
        "functions and clauses specifically. " + _NO_FENCES + "\n\n"
        "Code:\n" + code.strip()
    )


def build_correct_prompt(code, language, error_message=None, schema=None):
    """Correct: return fixed code plus an explanation of the corrections."""
    parts = [
        f"The following {language} code is broken or suboptimal.",
        "Return the corrected code first (no Markdown fences), then a "
        "short Markdown section titled 'Corrections' listing each change "
        "and why it was needed.",
    ]
    if error_message and error_message.strip():
        parts.append("Error message reported:\n" + error_message.strip())
    if schema and schema.strip():
        parts.append(
            "Only use tables and columns that exist in this schema:\n"
            + schema.strip()
        )
    parts.append("Code:\n" + code.strip())
    return "\n\n".join(parts)


def build_optimize_prompt(code, language, schema=None):
    """Optimize: suggest improvements without ever claiming measurements."""
    parts = [
        f"Review this {language} code for performance and readability.",
        "Produce Markdown with exactly these sections:\n"
        "1. 'Potential issues' — concrete problems you can see in the code\n"
        "2. 'Suggested indexes' — index suggestions with the query patterns "
        "they would serve (for SQL; skip for Python)\n"
        "3. 'Improvements' — rewrites or refactorings worth considering\n"
        "4. 'Assumptions' — everything you had to assume to give this advice",
        _ASSUMPTIONS,
        _NO_FENCES,
    ]
    if schema and schema.strip():
        parts.append(
            "Database schema for context:\n" + schema.strip()
        )
    parts.append("Code:\n" + code.strip())
    return "\n\n".join(parts)


def build_test_prompt(code, language, framework="pytest"):
    """Generate tests for code. Output should be runnable test code (not executed here)."""
    fw = "pytest" if framework.lower() == "pytest" else "unittest"
    return (
        f"Generate {fw} tests for the following {language} code. "
        "Return test code only, without Markdown fences. "
        "Include normal cases, edge cases, and clear assertions. "
        "Do not execute anything; do not include network calls. "
        "If the code is SQL, write Python tests that validate query structure/expected behavior assumptions as comments and deterministic string/parameter expectations where appropriate.\n\n"
        f"Code:\n{code.strip()}"
    )


def build_followup_prompt(code, language, instruction, history=None):
    """Refine existing code based on a follow-up instruction."""
    parts = [
        f"Refine the following {language} code based on the user's instruction.",
        "Return the updated code first (no Markdown fences), then a short Markdown section titled 'Changes' listing what changed.",
        "Preserve the user's intent and existing behavior unless the instruction asks to change it.",
        _NO_FENCES,
    ]
    if history:
        parts.append("Recent revision context:\n" + history.strip())
    parts.append("Current code:\n" + (code or "").strip())
    parts.append("Instruction:\n" + (instruction or "").strip())
    return "\n\n".join(parts)
