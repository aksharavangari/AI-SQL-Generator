"""Gemini client: one call path shared by every operation.

Hardening carried over from Phase 2 (all verified by tests):

* configurable timeout (HttpOptions.timeout is milliseconds) with the SDK
  retry budget bounded to 2 attempts so the UI never stalls for minutes;
* HTTP status codes mapped to user-safe messages that never include the
  API key or upstream response bodies;
* GEMINI_BASE_URL override so the whole suite runs against a local mock
  with zero external calls;
* responses validated (Markdown fences stripped, emptiness detectable);
* generated code is returned as text only — never executed here.
"""

import os

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from .. import config
from . import prompts

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class GenerationError(Exception):
    """A generation failure with a message that is safe to show the user."""


def clean_response(text):
    """Strip whitespace and any surrounding Markdown code fences."""
    out = (text or "").strip()
    if out.startswith("```"):
        first_newline = out.find("\n")
        if first_newline != -1:
            out = out[first_newline + 1:]
        if out.rstrip().endswith("```"):
            out = out.rstrip()[:-3]
        out = out.strip()
    return out


def _api_error_message(error, model):
    """Map a Gemini API error to a user-safe message. Never includes the key."""
    code = getattr(error, "code", None)
    if code == 400:
        return ("Gemini rejected the request (400). Check your prompt and the "
                "GEMINI_MODEL setting, then try again.")
    if code in (401, 403):
        return ("Gemini rejected GEMINI_API_KEY (401/403). Verify the key is "
                "correct and active in your environment, then restart Streamlit.")
    if code == 404:
        return (f"Model '{model}' is not available for this API key (404). Set "
                "GEMINI_MODEL to a model your account can use (for example "
                f"'{DEFAULT_MODEL}').")
    if code == 429:
        return ("Gemini rate limit or quota exceeded (429). Wait a moment and "
                "retry, or reduce GENERATION_DAILY_LIMIT usage.")
    if isinstance(code, int) and code >= 500:
        return f"Gemini is temporarily unavailable ({code}). Try again shortly."
    return "Gemini returned an unexpected response. Try again."


def call_model(api_key, prompt, genai_module=None):
    """Send one prompt to Gemini and return the cleaned response text.

    Raises GenerationError with a user-safe message on any failure.

    `genai_module` exists so tests can substitute a fake SDK module; the
    default is the real `google.genai` imported above.
    """
    sdk = genai_module if genai_module is not None else genai
    timeout_s = config.gemini_timeout_seconds()
    http_options = genai_types.HttpOptions(
        timeout=timeout_s * 1000,  # HttpOptions.timeout is milliseconds
        # One retry keeps transient blips working without the SDK's default
        # 5-attempt exponential backoff stalling the UI for minutes.
        retry_options=genai_types.HttpRetryOptions(attempts=2),
    )
    base_url = os.environ.get("GEMINI_BASE_URL", "").strip()
    if base_url:
        http_options.base_url = base_url
    model = os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
    try:
        with sdk.Client(api_key=api_key, http_options=http_options) as client:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
            )
    except httpx.TimeoutException:
        raise GenerationError(
            f"Gemini did not respond within {timeout_s} seconds. Increase "
            "GEMINI_TIMEOUT_SECONDS or retry."
        ) from None
    except genai_errors.APIError as error:
        raise GenerationError(_api_error_message(error, model)) from None
    except Exception as error:  # noqa: BLE001 - never leak internals or the key
        raise GenerationError(
            f"Could not reach Gemini ({type(error).__name__}). Check your "
            "connection and GEMINI_API_KEY, then retry."
        ) from None
    return clean_response(response.text)


def generate_code(api_key, language, description, schema=None, genai_module=None):
    """Generate code for a plain-English request (optionally schema-aware)."""
    prompt = prompts.build_generate_prompt(language, description, schema=schema)
    return call_model(api_key, prompt, genai_module=genai_module)
