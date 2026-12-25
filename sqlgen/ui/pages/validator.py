"""Code Validator, SQL Safety Analyzer, and Code Compare (static, no execution)."""

import streamlit as st

from sqlgen import examples, validation, validator
from sqlgen.diffutil import unified_diff, html_side_by_side, diff_stats


def render(username):
    st.title("Code Validator")
    st.caption("Static syntax checks, advisory SQL safety analysis, and code comparison. No code is executed.")

    code = st.session_state.get("generated", {}).get("code", "")
    tab_validate, tab_safety, tab_compare = st.tabs(["Syntax Validation", "SQL Safety", "Compare"])

    with tab_validate:
        left, right = st.columns([1.15, 0.85], gap="large")
        with left:
            with st.container(border=True):
                language = st.selectbox("Language / dialect", examples.DIALECTS, key="val_language")
                src = st.text_area("Code to validate", value=code, height=260, key="val_code",
                                   placeholder="Paste SQL or Python code here...")
                run = st.button("Validate Syntax", type="primary", use_container_width=True, key="val_run")
        with right:
            with st.container(border=True):
                st.markdown("#### Validation result")
                if run:
                    res = validator.validate_code(src, language)
                    if res.ok:
                        st.success(f"Syntax check passed ({res.statement_count} statement(s)).")
                    else:
                        st.error("Issues found.")
                    for issue in res.issues:
                        loc = ""
                        if issue.line:
                            loc = f" (line {issue.line}" + (f", col {issue.column}" if issue.column else "") + ")"
                        msg = f"[{issue.level.upper()}]{loc} {issue.message}"
                        if issue.level == "error":
                            st.error(msg)
                        elif issue.level == "warning":
                            st.warning(msg)
                        else:
                            st.info(msg)
                    if res.normalized:
                        with st.expander("Normalized/formatted SQL", expanded=False):
                            st.code(res.normalized, language="sql")
                    st.caption("Syntax validation is static and does not guarantee runtime/database correctness.")
                else:
                    st.info("Run validation to see results.")

    with tab_safety:
        left, right = st.columns([1.15, 0.85], gap="large")
        with left:
            with st.container(border=True):
                language_s = st.selectbox("SQL dialect", [d for d in examples.DIALECTS if d != "Python"], key="safe_language")
                src_s = st.text_area("SQL to analyze", value=code if code.strip() else "", height=260, key="safe_code",
                                     placeholder="Paste SQL to analyze for risky patterns...")
                run_s = st.button("Analyze Safety", type="primary", use_container_width=True, key="safe_run")
        with right:
            with st.container(border=True):
                st.markdown("#### Safety report")
                if run_s:
                    report = validator.analyze_sql_safety(src_s, language_s)
                    if report.safe:
                        st.success("No high/medium-risk patterns detected (advisory).")
                    else:
                        st.warning("Potentially risky patterns detected (advisory).")
                    st.caption(f"Statements analyzed: {report.statement_count}")
                    for f in report.findings:
                        msg = f"**{f.severity.upper()}**: {f.message}"
                        if f.recommendation:
                            msg += f"\n\nRecommendation: {f.recommendation}"
                        if f.statement:
                            msg += f"\n\nStatement: `{f.statement[:300]}`"
                        if f.severity == "high":
                            st.error(msg)
                        elif f.severity == "medium":
                            st.warning(msg)
                        else:
                            st.info(msg)
                    st.caption("Safety analysis is advisory only and cannot guarantee a query is safe.")
                else:
                    st.info("Run safety analysis to see results.")

    with tab_compare:
        st.markdown("#### Compare code")
        c1, c2 = st.columns(2, gap="large")
        with c1:
            original = st.text_area("Original", value=st.session_state.get("assistant_last_original", code), height=260, key="cmp_original")
        with c2:
            modified = st.text_area("Modified", value=st.session_state.get("assistant_last_revised", ""), height=260, key="cmp_modified")
        view = st.radio("View", ["Side-by-side", "Unified diff"], horizontal=True, key="cmp_view")
        if st.button("Compare", type="primary", key="cmp_run"):
            stats = diff_stats(original, modified)
            m1, m2, m3 = st.columns(3)
            m1.metric("Added lines", stats["added"])
            m2.metric("Removed lines", stats["removed"])
            m3.metric("Changed lines", stats["changed"])
            if view == "Unified diff":
                st.code(unified_diff(original, modified), language="diff")
            else:
                st.components.v1.html(html_side_by_side(original, modified), height=500, scrolling=True)
