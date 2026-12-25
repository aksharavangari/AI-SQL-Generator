"""AI service layer: prompt builders, hardened Gemini client, operations."""

from .client import (
    DEFAULT_MODEL,
    GenerationError,
    call_model,
    clean_response,
    generate_code,
)
from .operations import correct_code, explain_code, optimize_code
from .prompts import (
    build_correct_prompt,
    build_explain_prompt,
    build_generate_prompt,
    build_optimize_prompt,
    build_prompt,
)

__all__ = [
    "DEFAULT_MODEL",
    "GenerationError",
    "build_correct_prompt",
    "build_explain_prompt",
    "build_generate_prompt",
    "build_optimize_prompt",
    "build_prompt",
    "call_model",
    "clean_response",
    "correct_code",
    "explain_code",
    "generate_code",
    "optimize_code",
]
