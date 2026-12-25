"""Follow-up Code Assistant (natural-language refinement)."""

import streamlit as st

from sqlgen import examples, config, store, validation
from sqlgen.ai.prompts import build_followup_prompt
from sqlgen.diffutil import unified_diff
from sqlgen.ui import components
from sqlgen.ai.client import call_model


def render(username):
    st.title("Code Assistant")
    st.caption("Refine existing code with natural-language instructions. Revisions are stored per user.")

    base = st.session_state.get("generated", {}).get("code", "")
    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        with st.container(border=True):
            language = st.selectbox("Language / dialect", examples.DIALECTS, key="asst_language")
            current = st.text_area("Current code", value=st.session_state.get("assistant_code", base), height=220, key="asst_code")
            instruction = st.text_area("Instruction", height=120, key="asst_instruction",
                                       placeholder="e.g., Add pagination and handle empty input safely")
            run = st.button("Apply Instruction", type="primary", use_container_width=True,
                            disabled=(not (config.gemini_api_key() or "").strip()))
            if not (config.gemini_api_key() or "").strip():
                st.caption("AI service not configured. Add a server-side API key in deployment settings.")

        with st.container(border=True):
            st.markdown("#### Revision history")
            revisions = store.list_revisions(username, limit=10)
            if not revisions:
                st.caption("No revisions yet.")
            for rev in revisions:
                label = f"{rev['language']} — {rev['instruction'][:60]}"
                with st.expander(label):
                    st.code(rev["revised_code"], language="sql" if rev["language"] != "Python" else "python")
            if revisions and st.button("Clear revision history", key="clear_revisions"):
                store.clear_revisions(username)
                st.rerun()

    with right:
        with st.container(border=True):
            st.markdown("#### Revised code")
            if run:
                if not current.strip() or not instruction.strip():
                    st.warning("Provide both code and an instruction.")
                elif len(current) + len(instruction) > config.max_input_chars():
                    st.warning("Input is too long.")
                else:
                    recent = store.list_revisions(username, limit=3)
                    history = "\n".join([f"- {r['instruction']}" for r in recent])
                    prompt = build_followup_prompt(current, language, instruction, history=history)
                    out = components.run_ai_operation(username, "Working with Gemini...", lambda: call_model(components.api_key(), prompt))
                    if out:
                        store.save_revision(username, language, instruction.strip(), current, out)
                        st.session_state["assistant_code"] = out
                        st.session_state["assistant_last_original"] = current
                        st.session_state["assistant_last_revised"] = out
                        store.save_history(username, "generate", language, f"[followup] {instruction.strip()}", out)
                        st.rerun()
            revised = st.session_state.get("assistant_last_revised") or st.session_state.get("assistant_code")
            original = st.session_state.get("assistant_last_original", "")
            if revised:
                st.code(revised, language="sql" if language != "Python" else "python")
                components.code_actions(revised, "revised_code.txt", key_suffix="asst")
                if original:
                    with st.expander("Diff (original → revised)", expanded=False):
                        diff = unified_diff(original, revised, "original", "revised")
                        st.code(diff, language="diff")
            else:
                st.info("Revised code will appear here.")
