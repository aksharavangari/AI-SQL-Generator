"""Personal Dashboard: real user-specific stats and quick access."""

import time

import streamlit as st

from sqlgen import config, quota, store
from sqlgen.ui import components


_OPERATION_TITLES = {
    "generate": "Generations",
    "explain": "Explanations",
    "correct": "Fixes",
    "optimize": "Optimizations",
}


def _quick(label, page, description, key):
    with st.container(border=True):
        st.markdown(f"**{label}**")
        st.caption(description)
        if st.button(f"Open {label}", key=key, use_container_width=True):
            st.session_state["nav_page"] = page
            st.rerun()


def render(username):
    stats = store.dashboard_stats(username)
    remaining = quota.generation_remaining(username)
    limit = config.generation_daily_limit()
    history_on = store.history_enabled(username)

    st.title(f"Welcome back, {username}")
    st.caption("Your workspace overview. Metrics are based on your saved activity.")

    # Status row
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Total operations", stats["total_operations"])
    s2.metric("Generations", stats["total_generations"])
    s3.metric("Favourites", stats["favourites"])
    quota_label = "Unlimited" if remaining is None else f"{remaining}/{limit}"
    s4.metric("Quota left today", quota_label)

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        c1.write(f"**AI service:** {'Available' if components.api_configured() else 'Unavailable'}")
        c2.write(f"**History storage:** {'On' if history_on else 'Off'}")
        c3.write(f"**Role:** {st.session_state.get('role', 'user').title()}")
        if remaining is not None:
            st.caption("Quota resets at midnight (local time).")

    st.subheader("Developer tools")
    rows = [
        [("Code Generator", "Code Generator", "Generate SQL/Python from natural language.", "qa_gen"),
         ("Schema Assistant", "Schema Assistant", "Inspect schema and ER diagram.", "qa_schema"),
         ("Code Explainer", "Code Explainer", "Understand existing code.", "qa_exp"),
         ("Error Debugger", "Error Debugger", "Find and fix issues.", "qa_dbg")],
        [("Optimizer", "Optimizer", "Review performance/readability.", "qa_opt"),
         ("Code Validator", "Code Validator", "Static syntax and SQL safety checks.", "qa_val"),
         ("SQL Converter", "SQL Converter", "Convert SQL dialects.", "qa_conv"),
         ("Test Generator", "Test Generator", "Generate unit tests (not executed).", "qa_test")],
        [("Code Assistant", "Code Assistant", "Refine code with follow-up instructions.", "qa_asst"),
         ("History", "History", "Search and reuse past work.", "qa_hist"),
         ("Favourites", "Favourites", "Saved snippets.", "qa_fav"),
         ("Settings", "Settings", "Theme and preferences.", "qa_set")],
    ]
    for row in rows:
        cols = st.columns(4)
        for col, (label, page, desc, key) in zip(cols, row):
            with col:
                _quick(label, page, desc, key)

    left, right = st.columns([1.2, 0.8], gap="large")
    with left:
        st.subheader("Recent activity")
        if not stats["recent"]:
            st.info("No saved activity yet." if history_on else "History storage is off.")
        else:
            for op, language, prompt, created_at in stats["recent"][:8]:
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(created_at))
                label = _OPERATION_TITLES.get(op, op)
                display_prompt = (prompt or "").strip().replace("\n", " ")[:90]
                with st.container(border=True):
                    st.caption(f"{when} · {label} · {language}")
                    st.write(display_prompt or "(no prompt)")

    with right:
        st.subheader("Saved favourites")
        favs = store.list_favourites(username)[:5]
        if not favs:
            st.info("No favourites yet.")
        else:
            for fav in favs:
                with st.container(border=True):
                    st.caption(f"{fav['language']}")
                    st.write(fav["title"])
        st.subheader("Language distribution")
        if stats["by_language"]:
            total = sum(stats["by_language"].values()) or 1
            for lang, count in sorted(stats["by_language"].items(), key=lambda x: x[1], reverse=True):
                pct = count / total
                st.caption(f"{lang}: {count} ({pct:.0%})")
                st.progress(pct)
        else:
            st.caption("No language data yet.")
