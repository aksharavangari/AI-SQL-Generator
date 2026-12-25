"""Application shell: sidebar navigation and page routing.

Navigation is a sidebar radio (keyboard accessible, works identically in
AppTest and real browsers). The landing page after login stays the Code
Generator so existing behaviour and tests are preserved; every other view
is one click away.
"""

import pandas as pd
import streamlit as st

from sqlgen import auth
from sqlgen.ui import components, theme
from sqlgen.ui.pages import (
    assistant,
    converter,
    dashboard,
    debugger,
    explainer,
    favourites,
    generator,
    history,
    login,
    optimizer,
    schema_assistant,
    settings,
    test_generator,
    validator,
)

PAGES = [
    "Dashboard",
    "Code Generator",
    "Schema Assistant",
    "Code Explainer",
    "Error Debugger",
    "Optimizer",
    "Code Validator",
    "SQL Converter",
    "Test Generator",
    "Code Assistant",
    "History",
    "Favourites",
    "Settings",
]
DEFAULT_PAGE = "Code Generator"

_RENDERERS = {
    "Dashboard": dashboard.render,
    "Code Generator": generator.render,
    "Schema Assistant": schema_assistant.render,
    "Code Explainer": explainer.render,
    "Error Debugger": debugger.render,
    "Optimizer": optimizer.render,
    "Code Validator": validator.render,
    "SQL Converter": converter.render,
    "Test Generator": test_generator.render,
    "Code Assistant": assistant.render,
    "History": history.render,
    "Favourites": favourites.render,
    "Settings": settings.render,
}


def show_login():
    login.render()


_PAGE_ICONS = {
    "Dashboard": "⌂",
    "Code Generator": "⌘",
    "Schema Assistant": "◫",
    "Code Explainer": "◷",
    "Error Debugger": "◌",
    "Optimizer": "⚡",
    "Code Validator": "✓",
    "SQL Converter": "⇄",
    "Test Generator": "🧪",
    "Code Assistant": "✎",
    "History": "↺",
    "Favourites": "★",
    "Settings": "⚙",
}


def _render_sidebar(username, role):
    st.sidebar.markdown(
        """
        <div style="padding:4px 2px 10px 2px;">
          <div style="font-size:0.95rem;font-weight:700;color:var(--c-text_primary);letter-spacing:-0.01em;">
            SQL Generator
          </div>
          <div style="font-size:0.75rem;color:var(--c-text_muted);margin-top:2px;">
            Developer workspace
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # Initialize nav_page in session state if not present (avoids widget
    # default-value vs session-state conflict warning).
    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = DEFAULT_PAGE

    labels = [f"{_PAGE_ICONS.get(p, '•')}  {p}" for p in PAGES]
    label_to_page = dict(zip(labels, PAGES))
    current = st.session_state.get("nav_page", DEFAULT_PAGE)
    if current not in PAGES:
        current = DEFAULT_PAGE
    current_label = f"{_PAGE_ICONS.get(current, '•')}  {current}"
    # Sync widget state when navigation was changed programmatically.
    if st.session_state.get("_nav_sync") != current:
        st.session_state["nav_page_label"] = current_label
        st.session_state["_nav_sync"] = current
    choice = st.sidebar.radio(
        "Navigation", labels,
        key="nav_page_label",
        help="Switch workspace views",
    )
    page = label_to_page.get(choice, DEFAULT_PAGE)
    st.session_state["nav_page"] = page
    st.session_state["_nav_sync"] = page

    st.sidebar.divider()
    st.sidebar.markdown(
        f"<div style='font-size:0.82rem;color:var(--c-text_secondary);padding:0 2px;'>"
        f"<div style='font-weight:600;color:var(--c-text_primary);'>{username}</div>"
        f"<div style='color:var(--c-text_muted);'>{role}</div></div>",
        unsafe_allow_html=True,
    )
    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    show_users = False
    if role == "admin":
        st.sidebar.markdown("### Admin Panel")
        show_users = st.sidebar.button("View Registered Users", use_container_width=True)
    return page, show_users


def _render_admin_users():
    st.subheader("📋 Registered Users")
    st.dataframe(pd.DataFrame(auth.get_all_users(),
                              columns=["ID", "Username", "Role"]))


def run():
    """Render the logged-in application."""
    username = st.session_state.username
    role = st.session_state.role
    page, show_users = _render_sidebar(username, role)
    if show_users:
        _render_admin_users()
    _RENDERERS[page](username)
