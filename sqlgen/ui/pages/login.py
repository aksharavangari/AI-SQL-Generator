"""Authentication screen (Phase 7E): centered professional sign-in card.

No marketing panel, no theme toggle, no split layout.
Uses the application's global theme (last selected/persisted).
"""

import time

import streamlit as st

from sqlgen import auth, config, store


def _on_login_success(username, role):
    st.session_state.username = username
    st.session_state.role = role
    st.session_state.logged_in = True
    st.session_state["last_activity"] = time.time()
    st.session_state["nav_page"] = "Code Generator"
    # Preserve per-user theme preference only when this browser has no
    # explicit theme choice yet. Never override the browser's last theme.
    pref = store.get_theme(username)
    script = (
        "(function(){try{if(!localStorage.getItem('sqlgen_theme')){"
        "localStorage.setItem('sqlgen_theme','" + ("dark" if pref == "dark" else "light") + "');"
        "document.documentElement.setAttribute('data-theme','" + ("dark" if pref == "dark" else "light") + "');"
        "}}catch(e){}})();"
    )
    st.html("<script>" + script + "</script>", unsafe_allow_javascript=True)


def _switch(view: str):
    st.session_state["auth_view"] = view


def _logo():
    st.markdown(
        """
        <div class="auth-logo" aria-hidden="true">
          <svg width="40" height="40" viewBox="0 0 24 24" fill="none"
               xmlns="http://www.w3.org/2000/svg">
            <path d="M4 7.5C4 5.567 7.582 4 12 4s8 1.567 8 3.5-3.582 3.5-8 3.5S4 9.433 4 7.5Z"
                  stroke="currentColor" stroke-width="1.5"/>
            <path d="M4 12c0 1.933 3.582 3.5 8 3.5s8-1.567 8-3.5" stroke="currentColor" stroke-width="1.5"/>
            <path d="M4 7.5V16.5C4 18.433 7.582 20 12 20s8-1.567 8-3.5V7.5"
                  stroke="currentColor" stroke-width="1.5"/>
            <path d="M9 13l2 2 4-5" stroke="currentColor" stroke-width="1.5"
                  stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _auth_styles():
    st.markdown(
        """
        <style>
        .auth-logo {
            width: 48px; height: 48px;
            margin: 0 auto 12px auto;
            display: flex; align-items: center; justify-content: center;
            color: var(--c-accent);
            background: var(--c-accent_subtle);
            border: 1px solid var(--c-accent_border);
            border-radius: 12px;
        }
        .auth-title {
            text-align: center;
            font-size: 1.6rem;
            font-weight: 700;
            color: var(--c-text_primary);
            margin: 0 0 4px 0;
            letter-spacing: -0.02em;
        }
        .auth-subtitle {
            text-align: center;
            font-size: 0.92rem;
            color: var(--c-text_secondary);
            margin: 0 0 20px 0;
            line-height: 1.45;
        }
        /* Constrain and center the auth card column */
        [data-testid="stMainBlockContainer"] .auth-wrap {
            max-width: 440px;
            margin: 0 auto;
        }
        /* Tighten vertical spacing on auth page */
        .block-container:has(.auth-logo) {
            padding-top: max(3vh, 24px) !important;
            padding-bottom: 24px !important;
            max-width: 1120px !important;
        }
        /* Make the bordered auth container feel like a card */
        div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stVerticalBlock"] > div > .auth-logo) {
            max-width: 440px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render():
    _auth_styles()

    if st.session_state.pop("session_expired", False):
        st.warning("Your session expired due to inactivity. Please sign in again.")
    notice = st.session_state.pop("auth_notice", "")
    if notice:
        st.success(notice)

    st.markdown('<a href="#main-content" class="skip-link">Skip to main content</a>',
                unsafe_allow_html=True)

    view = st.session_state.get("auth_view", "login")
    if view not in ("login", "register"):
        view = "login"

    # Centered column layout (stacks on mobile)
    left, center, right = st.columns([0.9, 1.4, 0.9], gap="medium")
    with left:
        st.empty()
    with right:
        st.empty()

    with center:
        with st.container(border=True):
            _logo()
            if view == "login":
                st.markdown('<div id="main-content" class="auth-title">Welcome back</div>',
                            unsafe_allow_html=True)
                st.markdown('<div class="auth-subtitle">Sign in to your workspace</div>',
                            unsafe_allow_html=True)

                with st.form("login", clear_on_submit=True):
                    username = st.text_input("Username", key="login_user",
                                             placeholder="Enter your username",
                                             autocomplete="username")
                    password = st.text_input("Password", type="password", key="login_pass",
                                             placeholder="Enter your password",
                                             autocomplete="current-password")
                    submitted = st.form_submit_button("Sign in", use_container_width=True,
                                                      type="primary")
                    if submitted:
                        lock = auth.login_lock_remaining(username.strip())
                        if lock > 0:
                            st.error(f"Too many failed attempts. Try again in "
                                     f"{int(lock) + 1} seconds.")
                        else:
                            user = auth.login_user(username, password)
                            if user:
                                _on_login_success(*user)
                                st.rerun()
                            st.error("Invalid username or password.")

                st.divider()
                if st.button("Create an account", key="go_register",
                             use_container_width=True, type="tertiary"):
                    _switch("register")
                    st.rerun()

            else:
                st.markdown('<div id="main-content" class="auth-title">Create account</div>',
                            unsafe_allow_html=True)
                st.markdown('<div class="auth-subtitle">Set up your workspace account</div>',
                            unsafe_allow_html=True)

                with st.form("register", clear_on_submit=True):
                    can_register = config.registration_enabled()
                    username = st.text_input("Username", key="reg_user",
                                             placeholder="Choose a username",
                                             disabled=not can_register,
                                             autocomplete="username")
                    password = st.text_input("Password", type="password", key="reg_pass",
                                             placeholder="Create a password",
                                             disabled=not can_register,
                                             autocomplete="new-password")
                    min_len = config.registration_min_password_length()
                    st.caption(f"Minimum {min_len} characters. Use a strong, unique password.")
                    if not can_register:
                        st.info("Registration is currently disabled.")
                    submitted = st.form_submit_button("Create Account",
                                                      disabled=not can_register,
                                                      use_container_width=True,
                                                      type="primary")
                    if submitted:
                        ok, error = auth.register_user(username, password)
                        if ok:
                            st.session_state["auth_notice"] = "Account created. You can sign in now."
                            _switch("login")
                            st.rerun()
                        else:
                            st.error(error)

                st.divider()
                if st.button("Back to sign in", key="go_login",
                             use_container_width=True, type="tertiary"):
                    _switch("login")
                    st.rerun()


def show_login():
    render()
