"""Code Explainer: beginner-friendly or technical walkthroughs (Phase 7D).

Streamlit-native dual-pane layout. No HTML div wrappers around widgets.
"""

import streamlit as st

from sqlgen import store, validation
from sqlgen.ai import operations
from sqlgen.examples import DIALECTS
from sqlgen.ui import components


def render(username):
    st.title("📖 Code Explainer")
    st.write("Paste SQL or Python and get a step-by-step explanation of the "
             "important lines, functions and clauses.")

    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        toolbar = st.columns([2, 1])
        with toolbar[0]:
            language = st.selectbox("Language", DIALECTS, key="explain_dialect")
        with toolbar[1]:
            default_style = store.get_explanation_style(username)
            style = st.radio(
                "Style", ["Beginner-friendly", "Technical"],
                index=1 if default_style == "technical" else 0,
                key="explain_style", horizontal=True,
                help="Beginner-friendly walks through every step; Technical "
                     "assumes experienced developers.",
            )

        with st.container(border=True):
            code = st.text_area(
                "Code to explain:", height=240, key="explain_code",
                placeholder="SELECT ...\nFROM ...",
            )
            error = validation.validate_code_input(code, label="Code")
            api_key = components.api_key()
            components.render_api_key_notice()
            remaining = components.quota_caption(username)

            if st.button("📖 Explain Code",
                         disabled=(not api_key) or (remaining == 0) or bool(error),
                         use_container_width=True, type="primary",
                         key="exp_explain_btn"):
                if error:
                    st.warning(error)
                else:
                    style_key = "technical" if style == "Technical" else "beginner"
                    output = components.run_ai_operation(
                        username,
                        "Explaining with Gemini...",
                        lambda: operations.explain_code(api_key, code, language,
                                                        style=style_key),
                    )
                    if output:
                        st.session_state["explanation"] = {
                            "text": output, "language": language, "style": style,
                        }
                        store.save_history(username, "explain", language,
                                           f"{style} explanation", output,
                                           input_code=code)

    with right:
        with st.container(border=True):
            explanation = st.session_state.get("explanation")
            if explanation:
                st.caption(f"{explanation['language']} · {explanation['style']}")
                st.markdown(explanation["text"])
                st.download_button(
                    "⬇️ Download explanation.md",
                    data=explanation["text"], file_name="explanation.md",
                    mime="text/markdown", key="download_explanation",
                    use_container_width=True,
                )
            else:
                st.info("No explanation yet. Paste code on the left and select "
                        "**Explain Code** to see a beginner-friendly or "
                        "technical walkthrough here.")
