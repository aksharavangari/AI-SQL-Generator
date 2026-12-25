"""Favourites (Phase 7D): saved code snippets with copy / download / restore.

Streamlit-native containers, no wrapper divs or empty rectangles.
"""

import streamlit as st

from sqlgen import store
from sqlgen.ui import components


def _use_in_generator(prompt):
    if prompt:
        st.session_state["description"] = prompt
    st.session_state["nav_page"] = "Code Generator"


def _remove(username, fav_id):
    store.delete_favourite(username, fav_id)


def render(username):
    st.title("⭐ Favourites")
    st.write("Code you saved — copy it, download it or load it back into "
             "the workspace.")

    favourites = store.list_favourites(username)
    st.caption(f"{len(favourites)} saved {'item' if len(favourites) == 1 else 'items'}.")

    if not favourites:
        st.info("No favourites yet. Generate code and press ⭐ Save under "
                "the result to save it here.")
        return

    for fav_id, title, language, code, prompt, created_at in favourites:
        with st.expander(f"⭐ {title} · {language}"):
            if prompt:
                st.caption(f"From request: {prompt}")
            st.code(code, language="python" if language == "Python" else "sql",
                    line_numbers=True, wrap_lines=True)
            col_copy, col_dl, col_use, col_del = st.columns(4)
            with col_copy:
                components.render_copy_button(
                    code, element_id=f"genai-copy-fav-{fav_id}")
            with col_dl:
                ext = "py" if language == "Python" else "sql"
                st.download_button("⬇️ Download", data=code,
                                   file_name=f"favourite-{fav_id}.{ext}",
                                   mime="text/plain", key=f"fav_dl_{fav_id}",
                                   use_container_width=True)
            with col_use:
                st.button("🧩 Use in Generator", key=f"fav_use_{fav_id}",
                          on_click=_use_in_generator, args=(prompt,),
                          use_container_width=True)
            with col_del:
                st.button("🗑️ Remove", key=f"fav_del_{fav_id}",
                          on_click=_remove, args=(username, fav_id),
                          use_container_width=True)
