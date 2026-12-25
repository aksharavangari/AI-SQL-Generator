"""Optimizer: static-analysis review of SQL/Python performance and style (Phase 7D).

Streamlit-native dual-pane layout. No HTML div wrappers around widgets.
"""

import streamlit as st

from sqlgen import store, validation
from sqlgen.ai import operations
from sqlgen.diffutil import unified_diff
from sqlgen.examples import DIALECTS
from sqlgen.ui import components


def render(username):
    st.title("⚡ Optimizer")
    st.write("Get a static-analysis review: potential performance issues, "
             "index suggestions, readability improvements and the assumptions "
             "behind them.")

    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        language = st.selectbox("Language", DIALECTS, key="optimize_dialect")

        with st.container(border=True):
            code = st.text_area(
                "Code to review:", height=200, key="optimize_code",
                placeholder="SELECT * FROM orders WHERE DATE(placed_at) = '2024-01-01';",
            )
            with st.expander("📋 Optional database schema (better index advice)"):
                schema = st.text_area(
                    "Schema (CREATE TABLE statements):", height=140,
                    key="optimize_schema",
                    placeholder="CREATE TABLE orders (\n  id INTEGER PRIMARY KEY,\n  placed_at TIMESTAMP\n);",
                )
            st.caption("Suggestions are static analysis only — the code is "
                       "never executed or benchmarked by this app.")

            code_error = validation.validate_code_input(code, label="Code")
            schema_error = validation.validate_schema_input(schema)
            api_key = components.api_key()
            components.render_api_key_notice()
            remaining = components.quota_caption(username)

            if st.button("⚡ Analyze",
                         disabled=(not api_key) or (remaining == 0)
                         or bool(code_error) or bool(schema_error),
                         use_container_width=True, type="primary",
                         key="opt_analyze_btn"):
                if code_error:
                    st.warning(code_error)
                elif schema_error:
                    st.warning(schema_error)
                else:
                    schema_value = schema if schema and schema.strip() else None
                    output = components.run_ai_operation(
                        username,
                        "Analyzing with Gemini...",
                        lambda: operations.optimize_code(api_key, code, language,
                                                         schema=schema_value),
                    )
                    if output:
                        st.session_state["optimization"] = {
                            "text": output, "language": language, "original": code,
                        }
                        store.save_history(username, "optimize", language,
                                           "Optimization review", output,
                                           input_code=code)

    with right:
        with st.container(border=True):
            analysis = st.session_state.get("optimization")
            if analysis:
                st.caption(f"Static analysis · {analysis['language']} · "
                           "not a measured benchmark")
                st.markdown(analysis["text"])
                st.download_button(
                    "⬇️ Download review.md", data=analysis["text"],
                    file_name="review.md", mime="text/markdown",
                    key="download_review", use_container_width=True,
                )
                with st.expander("Compare original vs optimized version"):
                    original = analysis.get("original", code)
                    optimized = st.text_area("Optimized version to compare", key="opt_compare_code", height=160,
                                             placeholder="Paste the optimized code here to see a diff")
                    if original and optimized:
                        st.code(unified_diff(original, optimized, "original", "optimized"), language="diff")
                    else:
                        st.caption("Paste an optimized version to see a unified diff.")
            else:
                st.info("No review yet. Paste code on the left and select "
                        "**Analyze** to see issues, index suggestions and "
                        "improvements with explicit assumptions here.")
