"""Query History (Phase 7D): search, filter, restore and delete own entries.

Streamlit-native containers, no wrapper divs or empty rectangles.
"""

import time

import streamlit as st

from sqlgen import store
from sqlgen.examples import DIALECTS
from sqlgen.ui import components

_OPERATION_LABELS = {
    "generate": "Generate",
    "explain": "Explain",
    "correct": "Fix errors",
    "optimize": "Optimize",
}
_RESTORE_PAGE = {
    "generate": "Code Generator",
    "explain": "Code Explainer",
    "correct": "Error Debugger",
    "optimize": "Optimizer",
}
_RESTORE_KEY = {
    "generate": "description",
    "explain": "explain_code",
    "correct": "debug_code",
    "optimize": "optimize_code",
}


def _fmt_time(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


def _restore(entry_id, op, prompt, input_code):
    st.session_state[_RESTORE_KEY[op]] = (
        prompt if op == "generate" else (input_code or prompt)
    )
    st.session_state["nav_page"] = _RESTORE_PAGE[op]


def _delete(username, entry_id):
    store.delete_history(username, entry_id)


def render(username):
    st.title("🗂️ History")
    st.write("Your previous generations — search, restore or delete them.")

    if not store.history_enabled(username):
        st.info("History storage is turned off for your account. Enable it "
                "in Settings to start saving new entries. Existing entries "
                "are still listed below.")

    col_search, col_lang, col_op = st.columns([3, 1, 1])
    with col_search:
        search = st.text_input("Search requests", key="history_search",
                               placeholder="top customers, revenue, ...")
    with col_lang:
        language = st.selectbox("Language", ["All"] + DIALECTS,
                                key="history_lang")
    with col_op:
        operation = st.selectbox("Operation", ["All", "Generate", "Explain",
                                               "Fix errors", "Optimize"],
                                 key="history_op")
    op_filter = {v: k for k, v in _OPERATION_LABELS.items()}.get(operation)

    entries = store.list_history(
        username, search=search,
        language=None if language == "All" else language,
        operation=op_filter,
    )
    st.caption(f"{len(entries)} entr{'y' if len(entries) == 1 else 'ies'} "
               "match your filters.")

    if not entries:
        st.info("Nothing here yet. Generate some code and it will show up "
                "in this list.")
        return

    for entry_id, op, lang, prompt, input_code, output, created_at in entries:
        title = prompt.strip().replace("\n", " ")[:70] or "(no request text)"
        with st.expander(f"{_fmt_time(created_at)} · "
                         f"{_OPERATION_LABELS.get(op, op)} · {lang} — {title}"):
            st.caption(f"Request: {prompt}")
            if input_code:
                st.caption("Input code:")
                st.code(input_code, language="python" if lang == "Python" else "sql",
                        wrap_lines=True)
            st.caption("Result:")
            st.code(output, language="python" if lang == "Python" else "sql",
                    line_numbers=True, wrap_lines=True)

            col_restore, col_copy, col_dl, col_del = st.columns(4)
            with col_restore:
                st.button("↩️ Restore", key=f"hist_restore_{entry_id}",
                          help="Load this back into its workspace",
                          on_click=_restore,
                          args=(entry_id, op, prompt, input_code),
                          use_container_width=True)
            with col_copy:
                components.render_copy_button(
                    output, element_id=f"genai-copy-hist-{entry_id}")
            with col_dl:
                ext = "md" if op != "generate" else (
                    "py" if lang == "Python" else "sql")
                st.download_button("⬇️ Download", data=output,
                                   file_name=f"history-{entry_id}.{ext}",
                                   mime="text/plain", key=f"hist_dl_{entry_id}",
                                   use_container_width=True)
            with col_del:
                st.button("🗑️ Delete", key=f"hist_del_{entry_id}",
                          help="Delete only this entry",
                          on_click=_delete, args=(username, entry_id),
                          use_container_width=True)
