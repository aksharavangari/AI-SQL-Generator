"""SQL Dialect Converter (sqlglot, static)."""

import streamlit as st

from sqlgen import examples, converter, validation
from sqlgen.ui import components

SQL_DIALECTS = [d for d in examples.DIALECTS if d != "Python"]


def render(username):
    st.title("SQL Dialect Converter")
    st.caption("Convert SQL between supported dialects. Review output before use; conversions may be lossy.")

    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        with st.container(border=True):
            c1, c2 = st.columns(2)
            source = c1.selectbox("Source dialect", SQL_DIALECTS, key="conv_source")
            target_options = [d for d in SQL_DIALECTS if d != source] or SQL_DIALECTS
            target = c2.selectbox("Target dialect", target_options, key="conv_target")
            sql = st.text_area("Source SQL", height=280, key="conv_sql",
                               placeholder="Paste SQL to convert...")
            convert = st.button("Convert SQL", type="primary", use_container_width=True)

    with right:
        with st.container(border=True):
            st.markdown("#### Converted SQL")
            if convert:
                result = converter.convert_sql(sql, source, target)
                st.session_state["conv_result"] = result.__dict__
            result = st.session_state.get("conv_result")
            if not result:
                st.info("Converted SQL will appear here.")
                return
            if result.get("errors"):
                for e in result["errors"]:
                    st.error(e)
            if result.get("warnings"):
                for w in result["warnings"]:
                    st.warning(w)
            if result.get("converted"):
                st.code(result["converted"], language="sql")
                components.code_actions(result["converted"], "converted.sql", key_suffix="conv")
                st.caption("Review converted SQL for semantic equivalence. Unsupported constructs may require manual changes.")
            elif not result.get("errors"):
                st.info("No converted output.")
