"""Schema Assistant: paste, validate, preview DDL and visualize ER diagram."""

import streamlit as st

from sqlgen import validation
from sqlgen.examples import SAMPLE_SCHEMAS
from sqlgen.er import render_er_svg


def _use_schema():
    st.session_state["schema_input"] = st.session_state.get(
        "schema_assistant_input", "")
    st.session_state["nav_page"] = "Code Generator"


def _load_sample(name):
    st.session_state["schema_assistant_input"] = SAMPLE_SCHEMAS[name]


def _clear():
    st.session_state["schema_assistant_input"] = ""


def render(username):
    st.title("Schema Assistant")
    st.caption("Paste schema DDL, inspect tables/relationships, and visualize an ER diagram.")

    st.caption("Sample schemas")
    cols = st.columns(len(SAMPLE_SCHEMAS) + 1)
    for col, name in zip(cols, SAMPLE_SCHEMAS):
        with col:
            st.button(name, key=f"sa_sample_{name}", on_click=_load_sample,
                      args=(name,), use_container_width=True,
                      help=f"Load the {name} sample schema")
    with cols[-1]:
        st.button("Clear", key="sa_clear", on_click=_clear,
                  use_container_width=True)

    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        with st.container(border=True):
            schema = st.text_area(
                "CREATE TABLE statements", height=280,
                key="schema_assistant_input",
                placeholder="CREATE TABLE customers (\\n  id INTEGER PRIMARY KEY,\\n  name TEXT NOT NULL\\n);",
            )
            st.button("Use this schema in Generator", key="sa_use",
                      on_click=_use_schema, use_container_width=True,
                      type="primary")

    with right:
        with st.container(border=True):
            st.markdown("#### Schema preview")
            error = validation.validate_schema_input(schema)
            if error:
                st.error(error)
            elif not schema or not schema.strip():
                st.info("Paste a schema or load a sample to preview tables and relationships.")
            else:
                tables = validation.parse_schema_tables(schema)
                relationships = validation.parse_foreign_keys(schema)
                st.success(f"Parsed {len(tables)} table(s).")
                for name, columns in tables.items():
                    with st.expander(f"{name} ({len(columns)} columns)"):
                        if columns:
                            st.code(", ".join(columns), language="sql", wrap_lines=True)
                        else:
                            st.caption("No column definitions parsed — check the DDL.")
                if relationships:
                    st.caption("Relationships (REFERENCES)")
                    st.code(", ".join(relationships), language="sql", wrap_lines=True)

    st.markdown("#### ER diagram")
    if schema and schema.strip() and not validation.validate_schema_input(schema):
        svg = render_er_svg(schema)
        if svg:
            st.markdown(
                f'<div style="overflow:auto;border:1px solid var(--c-border);border-radius:12px;padding:8px;background:var(--c-surface);">{svg}</div>',
                unsafe_allow_html=True,
            )
            st.caption("Diagram is generated from parsed schema (best-effort). Review complex constraints manually.")
        else:
            st.info("No tables detected for diagram.")
