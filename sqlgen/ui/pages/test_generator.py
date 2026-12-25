"""AI Test Case Generator (mockable, no execution)."""

import streamlit as st

from sqlgen import examples, config, store, validation
from sqlgen.ai.prompts import build_test_prompt
from sqlgen.ui import components
from sqlgen.ai.client import call_model


def render(username):
    st.title("AI Test Generator")
    st.caption("Generate test cases for code. Generated tests are not executed automatically.")

    code = st.session_state.get("generated", {}).get("code", "")
    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        with st.container(border=True):
            language = st.selectbox("Language / dialect", examples.DIALECTS, key="test_language")
            framework = st.selectbox("Test framework", ["pytest", "unittest"], key="test_framework")
            src = st.text_area("Code to test", value=code, height=260, key="test_code")
            st.caption(f"Max input length: {config.max_input_chars()} characters.")
            run = st.button("Generate Tests", type="primary", use_container_width=True,
                            disabled=(not (config.gemini_api_key() or "").strip()))
            if not (config.gemini_api_key() or "").strip():
                st.caption("AI service not configured. Add a server-side API key in deployment settings.")

    with right:
        with st.container(border=True):
            st.markdown("#### Generated tests")
            if run:
                if not src.strip():
                    st.warning("Provide code to generate tests for.")
                elif len(src) > config.max_input_chars():
                    st.warning("Input is too long.")
                else:
                    prompt = build_test_prompt(src, language, framework=framework)
                    out = components.run_ai_operation(username, "Working with Gemini...", lambda: call_model(components.api_key(), prompt))
                    if out:
                        st.session_state["generated_tests"] = {"code": out, "framework": framework}
                        store.save_history(username, "generate", language, f"[tests:{framework}] {src[:200]}", out)
                        st.rerun()
            result = st.session_state.get("generated_tests")
            if not result:
                st.info("Generated tests will appear here.")
                return
            st.code(result["code"], language="python")
            ext = "py"
            components.code_actions(result["code"], f"generated_tests.{ext}", key_suffix="tests")
            st.caption("Review tests before running them. Tests are never executed by this app.")
