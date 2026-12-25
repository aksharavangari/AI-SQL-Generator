"""Session inactivity timeout (per Streamlit session)."""

import time

import streamlit as st

from . import config


def session_alive():
    """Refresh activity time; clear the session when it has timed out."""
    if not st.session_state.get("logged_in"):
        return True
    now = time.time()
    timeout = config.session_timeout_seconds()
    if timeout <= 0:
        st.session_state["last_activity"] = now
        return True
    last = st.session_state.get("last_activity")
    if last is None:
        # logged_in without an activity timestamp is an inconsistent state
        # (the login path always sets it); expire it rather than granting a
        # session that can never time out.
        st.session_state.clear()
        st.session_state["session_expired"] = True
        return False
    if now - last > timeout:
        st.session_state.clear()
        st.session_state["session_expired"] = True
        return False
    st.session_state["last_activity"] = now
    return True
