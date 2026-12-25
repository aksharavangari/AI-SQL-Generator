"""Error Debugger: paste broken code + the error, get corrected code (Phase 7D).

Streamlit-native dual-pane layout. No HTML div wrappers around widgets.
"""

import streamlit as st

from sqlgen import store, validation
from sqlgen.ai import operations
from sqlgen.diffutil import unified_diff
from sqlgen.examples import DIALECTS
from sqlgen.ui import components


def render(username):
    st.title("🔧 Error Debugger")
    st.write("Paste the code that fails and, if you have it, the error message. "
             "You get corrected code plus an explanation of every change.")

    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        language = st.selectbox("Language", DIALECTS, key="debug_dialect")

        with st.container(border=True):
            code = st.text_area("Broken code:", height=200, key="debug_code",
                                placeholder="SELECT nam FROM customers WHERE id = ;")
            error_message = st.text_area(
                "Error message (optional):", height=90, key="debug_error",
                placeholder="Syntax error near 'FROM' ...",
            )
            code_error = validation.validate_code_input(code, label="Code")
            api_key = components.api_key()
            components.render_api_key_notice()
            remaining = components.quota_caption(username)

            if st.button("🔧 Suggest Fix",
                         disabled=(not api_key) or (remaining == 0)
                         or bool(code_error),
                         use_container_width=True, type="primary",
                         key="dbg_fix_btn"):
                if code_error:
                    st.warning(code_error)
                else:
                    output = components.run_ai_operation(
                        username,
                        "Finding the fix with Gemini...",
                        lambda: operations.correct_code(
                            api_key, code, language,
                            error_message=error_message or None,
                        ),
                    )
                    if output:
                        st.session_state["correction"] = {
                            "text": output, "language": language, "original": code,
                        }
                        store.save_history(username, "correct", language,
                                           error_message.strip() or "Fix requested",
                                           output, input_code=code)

    with right:
        with st.container(border=True):
            correction = st.session_state.get("correction")
            if correction:
                st.caption(f"Suggested fix · {correction['language']}")
                text = correction["text"]
                marker = "\nCorrections"
                if marker in text:
                    code_part, explain_part = text.split(marker, 1)
                    components.render_code_card(
                        code_part.strip(), correction["language"],
                        caption="Corrected code:",
                        copy_id="genai-copy-fix",
                        download_key="download_fix",
                    )
                    st.markdown("### Corrections" + explain_part)
                else:
                    st.markdown(text)
                original = correction.get("original", "")
                corrected = code_part.strip() if marker in text else ""
                if original and corrected:
                    with st.expander("Diff (original → corrected)", expanded=False):
                        st.code(unified_diff(original, corrected, "original", "corrected"), language="diff")
                st.download_button(
                    "⬇️ Download fix.md", data=text, file_name="fix.md",
                    mime="text/markdown", key="download_fix_md",
                    use_container_width=True,
                )
            else:
                st.info("No fix yet. Paste failing code on the left and select "
                        "**Suggest Fix** to see a corrected version here.")
