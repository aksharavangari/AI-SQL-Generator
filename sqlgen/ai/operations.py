"""AI operations: explain, correct and optimize (generate lives in client).

Each operation is a thin, testable wrapper around its dedicated prompt
builder plus the shared hardened call path. Nothing here ever executes the
code it receives or returns — output is plain text for display only.
"""

from . import prompts
from .client import call_model


def explain_code(api_key, code, language, style="beginner", genai_module=None):
    """Explain SQL/Python code in a beginner-friendly or technical style."""
    prompt = prompts.build_explain_prompt(code, language, style=style)
    return call_model(api_key, prompt, genai_module=genai_module)


def correct_code(api_key, code, language, error_message=None, schema=None,
                 genai_module=None):
    """Return corrected code followed by an explanation of the changes."""
    prompt = prompts.build_correct_prompt(
        code, language, error_message=error_message, schema=schema
    )
    return call_model(api_key, prompt, genai_module=genai_module)


def optimize_code(api_key, code, language, schema=None, genai_module=None):
    """Return a static-analysis review with explicit assumptions."""
    prompt = prompts.build_optimize_prompt(code, language, schema=schema)
    return call_model(api_key, prompt, genai_module=genai_module)
