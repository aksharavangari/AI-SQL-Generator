"""Shared UI components used by more than one page."""

import base64

import streamlit as st

from sqlgen import config, quota, store
from sqlgen.ai import GenerationError
from sqlgen.examples import HIGHLIGHT_LANGUAGE
from sqlgen.validation import find_schema_mismatches

NO_API_KEY_NOTICE = (
    "AI service is not available right now. Please try again later."
)


def api_key():
    """Configured Gemini key (env or Streamlit secrets). Never displayed/logged."""
    return config.gemini_api_key()


def api_configured():
    return bool(api_key())


def render_api_status():
    """Safe configuration status indicator (never exposes the key)."""
    if api_configured():
        st.caption("AI service: available")
    else:
        st.caption("AI service: unavailable")


def render_api_key_notice():
    if not api_configured():
        st.info(NO_API_KEY_NOTICE)


def quota_caption(username):
    """Render the remaining-quota caption. Returns the remaining count."""
    remaining = quota.generation_remaining(username)
    if remaining is not None:
        limit = config.generation_daily_limit()
        st.caption(f"Generation quota: {remaining} of {limit} left today "
                   "(resets at midnight, local time).")
    return remaining


def run_ai_operation(username, status_label, call):
    """Reserve quota, run `call()`, refund on failure or empty output.

    Shared by every AI page so quota accounting is identical everywhere:
    a slot is consumed before the API call (atomic, no overshoot) and
    refunded whenever nothing was delivered to the user.

    Returns the operation output (str) or None on failure.
    """
    remaining = quota.generation_remaining(username)
    if remaining is not None and not quota.record_generation(username):
        st.error("Daily generation limit reached. Try again after midnight "
                 "(local time).")
        return None
    with st.status(status_label, expanded=True) as status:
        try:
            output = call()
        except GenerationError as error:
            status.update(label="Operation failed", state="error",
                          expanded=False)
            st.error(str(error))
            if remaining is not None:
                quota.release_generation(username)
            return None
        status.update(label="Done", state="complete", expanded=False)
    if output:
        return output
    if remaining is not None:
        quota.release_generation(username)
    st.warning("The model returned no result. Try again.")
    return None


def render_copy_button(code, element_id="genai-copy-btn"):
    # Base64 payload keeps quotes/newlines out of the HTML attribute.
    # Constraints discovered by probing Streamlit 1.69's st.html pipeline:
    #   * every on* handler attribute (onclick, onerror, ...) is sanitized away
    #   * <script> blocks DO execute — but any literal "<" inside the script
    #     content (e.g. "i < n") silently prevents the script from running,
    #     so all comparisons below use ">=" / "!" forms instead.
    # The bind attempt is deferred and retried because the script may run
    # before Streamlit has inserted the button element into the DOM.
    payload = base64.b64encode(code.encode("utf-8")).decode("ascii")
    script = (
        "window.__genaiScriptRuns=(window.__genaiScriptRuns||0)+1;"
        "(function(){var tries=0;"
        "function attempt(){"
        f"var b=document.getElementById('{element_id}');"
        "if(b&&!b.__genaiBound){b.__genaiBound=true;"
        "b.addEventListener('click',async function(){"
        "var original=b.textContent;"
        "try{var bin=atob(b.dataset.code);var bytes=new Uint8Array(bin.length);"
        "for(var i=0;!(i>=bin.length);i++){bytes[i]=bin.charCodeAt(i);}"
        "await navigator.clipboard.writeText(new TextDecoder('utf-8').decode(bytes));"
        "b.textContent='✅ Copied!';}"
        "catch(e){b.textContent='⚠️ Copy failed';}"
        "setTimeout(function(){b.textContent=original;},2000);});return;}"
        "if(!b&&!(tries>=100)){tries++;setTimeout(attempt,50);}}"
        "setTimeout(attempt,0);})();"
    )
    assert "<" not in script, "st.html scripts must not contain '<'"
    st.html(
        f'<button id="{element_id}" data-code="{payload}" '
        'style="background:#3b6ef5;color:#ffffff;border:none;border-radius:8px;'
        'padding:6px 14px;cursor:pointer;font-size:14px;margin:4px 0;">'
        "📋 Copy</button><script>" + script + "</script>",
        unsafe_allow_javascript=True,
    )


def render_download(code, dialect, key):
    ext = "py" if dialect == "Python" else "sql"
    st.download_button(
        f"⬇️ Download .{ext}",
        data=code,
        file_name=f"generated.{ext}",
        mime="text/plain",
        key=key,
    )


def render_code_card(code, dialect, caption=None, copy_id="genai-copy-btn",
                     download_key="download_generated"):
    """Syntax-highlighted code with copy + download actions."""
    if caption:
        st.caption(caption)
    st.code(
        code,
        language=HIGHLIGHT_LANGUAGE.get(dialect, "sql"),
        line_numbers=True,
        wrap_lines=True,
    )
    col_copy, col_download = st.columns([1, 1])
    with col_copy:
        render_copy_button(code, element_id=copy_id)
    with col_download:
        render_download(code, dialect, download_key)


def render_generator_output():
    """Render the persisted generator output (Phase 2 behaviour, unchanged)."""
    generated = st.session_state.get("generated")
    if not generated:
        st.info("No code generated yet. Describe your request or pick an "
                "example below, then select Generate Code.")
        return
    st.subheader("Generated code")
    st.caption(f"Dialect: {generated['dialect']} · requested: "
               f"“{generated['prompt']}”")
    schema = st.session_state.get("schema_input", "")
    if schema and schema.strip():
        analysis = find_schema_mismatches(generated["code"], schema)
        if analysis["unknown_tables"]:
            st.warning(
                "Potential schema mismatch — this query references "
                f"{', '.join('`' + t + '`' for t in analysis['unknown_tables'])}, "
                "which are not defined in the schema you provided. "
                "Verify the names before running the query."
            )
        if analysis["unknown_columns"]:
            details = "; ".join(
                f"`{ref}` (table `{table}` has: {', '.join(cols)})"
                for ref, table, cols in analysis["unknown_columns"]
            )
            st.warning("Potential schema mismatch — column(s) not found: "
                       + details)
    st.code(
        generated["code"],
        language=HIGHLIGHT_LANGUAGE.get(generated["dialect"], "sql"),
        line_numbers=True,
        wrap_lines=True,
    )
    col_copy, col_download = st.columns([1, 1])
    with col_copy:
        render_copy_button(generated["code"])
    with col_download:
        render_download(generated["code"], generated["dialect"],
                        "download_generated")
    _render_action_buttons(generated)


def _nav_to(page, **state):
    for key, value in state.items():
        st.session_state[key] = value
    st.session_state["nav_page"] = page


def _render_action_buttons(generated):
    """Explain / correct / optimize shortcuts in the generator workspace."""
    st.caption("Continue with this code:")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.button(
            "🧩 Explain", key="act_explain", use_container_width=True,
            on_click=_nav_to,
            args=("Code Explainer",),
            kwargs={"explain_code": generated["code"],
                    "explain_dialect": generated["dialect"]},
            help="Explain this code step by step",
        )
    with col2:
        st.button(
            "🔧 Fix errors", key="act_correct", use_container_width=True,
            on_click=_nav_to,
            args=("Error Debugger",),
            kwargs={"debug_code": generated["code"],
                    "debug_dialect": generated["dialect"]},
            help="Get a corrected version of this code",
        )
    with col3:
        st.button(
            "⚡ Optimize", key="act_optimize", use_container_width=True,
            on_click=_nav_to,
            args=("Optimizer",),
            kwargs={"optimize_code": generated["code"],
                    "optimize_dialect": generated["dialect"]},
            help="Review performance and readability",
        )
