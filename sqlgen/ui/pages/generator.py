"""Code Generator workspace (Phase 7D).

Streamlit-native dual-pane layout with st.columns and st.container(border=True).
No HTML div wrappers around widgets; no min-height; no empty rectangles.
Compact empty state before generation; full actions after generation.
"""

import time

import streamlit as st

from sqlgen import config, quota, store, validation
from sqlgen.ai import GenerationError, generate_code
from sqlgen.examples import DIALECTS, EXAMPLES, SAMPLE_SCHEMAS
from sqlgen.ui import components


def _load_example(text):
    st.session_state["description"] = text


def _load_sample_schema(name):
    st.session_state["schema_input"] = SAMPLE_SCHEMAS[name]


def _clear_schema():
    st.session_state["schema_input"] = ""


def render(username):
    st.title("Code Generator")
    st.caption("Describe what you need. Review the result before using it.")
    if st.session_state.pop("just_generated", False):
        st.toast("Code generated", icon="✅")

    # Before generation: single full-width input column (no wasted empty output pane).
    # After generation: balanced two-column workspace.
    has_output = bool(st.session_state.get("generated"))
    if has_output:
        left, right = st.columns([1.05, 0.95], gap="large")
    else:
        left = st.container()
        right = None

    with left:
        with st.container(border=True):
            language = st.selectbox("Language / dialect", DIALECTS, key="gen_language")

            st.caption("Example prompts")
            example_cols = st.columns(3)
            for col, (label, text) in zip(example_cols, EXAMPLES[language]):
                with col:
                    st.button(label, key=f"example_{label}", on_click=_load_example,
                              args=(text,), help=text, use_container_width=True)

            description = st.text_area(
                "Describe your query", height=170, key="description",
                placeholder="Example: Find the top 5 customers by total purchase amount.",
            )
            st.caption("Your request is sent to Gemini. Omit confidential data.")

            with st.expander("Optional database schema (schema-aware generation)"):
                st.caption("Paste CREATE TABLE statements so queries use your real "
                           "table and column names. Leave empty to skip.")
                schema_input = st.text_area(
                    "Schema (CREATE TABLE statements)", height=160, key="schema_input",
                    placeholder="CREATE TABLE customers (\n  id INTEGER PRIMARY KEY,\n  name TEXT\n);",
                )
                sample_names = list(SAMPLE_SCHEMAS)
                row1 = st.columns(2)
                row2 = st.columns(2)
                for col, name in zip(row1, sample_names[:2]):
                    with col:
                        st.button(f"Sample: {name}", key=f"sample_{name}",
                                  on_click=_load_sample_schema, args=(name,),
                                  use_container_width=True,
                                  help=f"Fill the schema box with the {name} sample")
                for col, name in zip(row2, sample_names[2:]):
                    with col:
                        st.button(f"Sample: {name}", key=f"sample_{name}",
                                  on_click=_load_sample_schema, args=(name,),
                                  use_container_width=True,
                                  help=f"Fill the schema box with the {name} sample")
                st.button("Clear schema", key="sample_clear",
                          on_click=_clear_schema)
                schema_error = validation.validate_schema_input(schema_input)
                if schema_error:
                    st.warning(schema_error)

            api_key = components.api_key()
            components.render_api_status()
            components.render_api_key_notice()
            remaining = components.quota_caption(username)

            max_chars = config.generation_max_input_chars()
            too_long = bool(description) and len(description) > max_chars
            if too_long:
                st.warning(f"Your description is {len(description)} characters; the "
                           f"limit is {max_chars}. Shorten it and try again.")

            generate_clicked = st.button(
                "Generate Code",
                disabled=(not api_key) or (remaining == 0) or too_long
                or bool(schema_error),
                use_container_width=True,
                type="primary",
                key="gen_generate_btn",
            )

            if generate_clicked:
                if not description.strip():
                    st.warning("Please describe what you want the code to do.")
                elif remaining is not None and not quota.record_generation(username):
                    st.error("Daily generation limit reached. Try again after midnight "
                             "(local time).")
                else:
                    schema = schema_input if schema_input and schema_input.strip() else None
                    with st.status("Generating code with Gemini...", expanded=True) as status:
                        try:
                            code = generate_code(api_key, language, description.strip(),
                                                 schema=schema)
                        except GenerationError as error:
                            status.update(label="Generation failed", state="error",
                                          expanded=False)
                            st.error(str(error))
                            code = None
                        else:
                            status.update(label="Code generated", state="complete",
                                          expanded=False)
                    if code:
                        st.session_state["generated"] = {
                            "code": code,
                            "dialect": language,
                            "prompt": description.strip(),
                            "created_at": time.time(),
                        }
                        store.save_history(username, "generate", language,
                                           description.strip(), code)
                        st.session_state["just_generated"] = True
                        st.rerun()
                    else:
                        if remaining is not None:
                            quota.release_generation(username)
                        if code is not None:
                            st.warning("The model returned no code. Try rephrasing your request.")
                        if "generated" in st.session_state:
                            del st.session_state["generated"]

    if right is not None:
        with right:
            with st.container(border=True):
                components.render_generator_output()
    elif not st.session_state.get("generated"):
        st.info("No code generated yet. Describe your request and select Generate Code.")
