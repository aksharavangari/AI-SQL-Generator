"""Settings (Phase 7D): theme, history storage, explanation style, account, data control.

Streamlit-native containers, no wrapper divs or empty rectangles.
Per-user theme is synced to browser localStorage when changed here.
"""

import os

import streamlit as st

from sqlgen import config, store


def _apply_theme():
    choice = st.session_state.get("settings_theme", "Light")
    selected = "dark" if choice == "Dark" else "light"
    st.session_state["theme"] = selected
    store.set_theme(st.session_state.username, selected)
    # Sync browser persistence (client-side theme is authoritative)
    st.html(
        "<script>(function(){try{localStorage.setItem('sqlgen_theme','"
        + selected + "');document.documentElement.setAttribute('data-theme','"
        + selected + "');}catch(e){}})();</script>",
        unsafe_allow_javascript=True,
    )


def _apply_history_toggle():
    enabled = bool(st.session_state.get("settings_history", True))
    store.set_history_enabled(st.session_state.username, enabled)


def _apply_style():
    choice = st.session_state.get("settings_style", "Beginner-friendly")
    store.set_explanation_style(
        st.session_state.username,
        "technical" if choice == "Technical" else "beginner",
    )


def _wipe_history(username):
    st.session_state["history_wiped"] = store.clear_history(username)


def render(username):
    st.title("Settings")
    st.caption("Workspace preferences, privacy controls, and account information.")
    settings = store.get_settings(username)
    role = st.session_state.get("role", "user")

    with st.container(border=True):
        st.subheader("Appearance")
        st.radio(
            "Theme", ["Light", "Dark"],
            index=1 if settings["theme"] == "dark" else 0,
            key="settings_theme", horizontal=True,
            on_change=_apply_theme,
            help="Applies across the application and is remembered for this account and browser.",
        )
        st.caption("Theme is stored in browser preferences (theme only) and your account settings.")

    with st.container(border=True):
        st.subheader("Data & privacy")
        st.toggle(
            "Save my history (prompts and generated code)",
            value=settings["history_enabled"], key="settings_history",
            on_change=_apply_history_toggle,
            help="Off = new generations are not stored. Credentials and API "
                 "keys are never stored in history, logs, or settings.",
        )
        st.radio(
            "Default explanation style",
            ["Beginner-friendly", "Technical"],
            index=1 if settings["explanation_style"] == "technical" else 0,
            key="settings_style", horizontal=True,
            on_change=_apply_style,
        )
        api_set = bool(config.gemini_api_key())
        st.caption("AI service: " + ("Available" if api_set else "Unavailable"))

    with st.container(border=True):
        st.subheader("Account")
        st.write(f"Signed in as **{username}** ({role}).")
        st.caption(f"Minimum password length: "
                   f"{config.registration_min_password_length()} characters · "
                   f"Session timeout: {config.session_timeout_seconds()} s "
                   "(0 = never) · Login attempts: "
                   f"{config.login_max_attempts()} before "
                   f"{config.login_lockout_seconds()} s lockout.")

    with st.container(border=True):
        st.subheader("Danger zone")
        st.warning("Deleting history cannot be undone. Favourites and your "
                   "account are not affected.")
        confirm = st.checkbox(
            "I understand this permanently deletes all my history entries",
            key="history_confirm",
        )
        if st.button("Delete all my history", key="history_wipe",
                     disabled=not confirm, type="primary",
                     use_container_width=True):
            _wipe_history(username)
        if "history_wiped" in st.session_state:
            st.success(f"Deleted {st.session_state.pop('history_wiped')} "
                       "history entries.")
