"""Streamlit SQL and Python generator. Generated code is displayed, never run."""

import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import closing

import pandas as pd
import streamlit as st
from google import genai

ITERATIONS = 600_000


def get_db():
    return sqlite3.connect("users.db")


def hash_password(password):
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${key.hex()}"


def verify_password(password, stored):
    try:
        algorithm, count, salt, expected = stored.split("$")
        if algorithm != "pbkdf2_sha256" or int(count) != ITERATIONS:
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), ITERATIONS
        )
        return hmac.compare_digest(derived, bytes.fromhex(expected))
    except (ValueError, AttributeError):
        return False


def init_db():
    with closing(get_db()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)


def register_user(username, password):
    username = username.strip()
    if not username or username.casefold() == "admin" or not password.strip():
        return False
    try:
        with closing(get_db()) as conn, conn:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, hash_password(password), "user"),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def login_user(username, password):
    username = username.strip()
    if not username or not password:
        return None
    # The optional administrator is configured locally. Never trust a legacy
    # seeded admin record, even when an old users.db is present.
    if username.casefold() == "admin":
        configured = os.environ.get("APP_ADMIN_PASSWORD", "")
        if configured.strip() and hmac.compare_digest(password.encode(), configured.encode()):
            return "admin", "admin"
        return None

    with closing(get_db()) as conn, conn:
        row = conn.execute(
            "SELECT id, password FROM users WHERE username=? AND role='user'",
            (username,),
        ).fetchone()
        if not row or not isinstance(row[1], str):
            return None
        user_id, stored = row
        if verify_password(password, stored):
            return username, "user"
        # Upgrade a legacy ordinary account only after a successful login.
        if len(stored) == 64 and stored.isascii() and hmac.compare_digest(
            stored, hashlib.sha256(password.encode()).hexdigest()
        ):
            changed = conn.execute(
                "UPDATE users SET password=? WHERE id=? AND password=? AND role='user'",
                (hash_password(password), user_id, stored),
            )
            if changed.rowcount == 1:
                return username, "user"
    return None


def get_all_users():
    with closing(get_db()) as conn:
        return conn.execute(
            "SELECT id, username, role FROM users WHERE role='user' ORDER BY id"
        ).fetchall()


def show_login():
    st.title("🔐 Login / Registration")
    tab1, tab2 = st.tabs(["Login", "Register"])
    with tab1:
        with st.form("login", clear_on_submit=True):
            username = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_pass")
            if st.form_submit_button("Login"):
                user = login_user(username, password)
                if user:
                    st.session_state.username, st.session_state.role = user
                    st.session_state.logged_in = True
                    st.rerun()
                st.error("Invalid credentials")
    with tab2:
        with st.form("register", clear_on_submit=True):
            username = st.text_input("New Username", key="reg_user")
            password = st.text_input("New Password", type="password", key="reg_pass")
            if st.form_submit_button("Register"):
                if register_user(username, password):
                    st.success("Registration successful. Please log in.")
                else:
                    st.error("Enter a nonempty password and an available, nonempty username.")


def generate_code(api_key, language, description):
    prompt = (
        f"Write {language} code for the following request. "
        "Return just the code, without Markdown fences.\n\n" + description
    )
    with genai.Client(api_key=api_key) as client:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite",
            contents=prompt,
        )
        return (response.text or "").strip()


def show_generator():
    st.sidebar.text(f"👤 {st.session_state.username}")
    st.sidebar.write(f"Role: {st.session_state.role}")
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()

    if st.session_state.role == "admin":
        st.sidebar.markdown("### 👑 Admin Panel")
        if st.sidebar.button("View Registered Users"):
            st.subheader("📋 Registered Users")
            st.dataframe(pd.DataFrame(get_all_users(), columns=["ID", "Username", "Role"]))

    st.title("🤖 AI SQL & Python Query Generator")
    st.write("Describe your SQL or Python query in plain English.")
    language = st.selectbox("Generate", ["SQL", "Microsoft SQL Server (T-SQL)", "Python"])
    description = st.text_area(
        "Describe your query:", height=150,
        placeholder="Example: Find the top 5 customers by total purchase amount.",
    )
    st.caption("Your request goes to Gemini. Omit confidential data and review the result before use.")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        st.info("Set GEMINI_API_KEY locally and restart Streamlit to enable generation.")
    if st.button("Generate Code", disabled=not api_key):
        if not description.strip():
            st.warning("Please describe what you want the code to do.")
            return
        with st.spinner("Generating code..."):
            try:
                code = generate_code(api_key, language, description.strip())
            except Exception:
                st.error("Generation failed. Check your connection, Gemini key, model and quota.")
                return
        if code:
            st.subheader("Generated code")
            st.code(code, language="python" if language == "Python" else "sql")
        else:
            st.warning("The model returned no code. Try rephrasing your request.")


def main():
    st.set_page_config(page_title="AI SQL & Python Query Generator", layout="centered")
    init_db()
    if st.session_state.get("logged_in"):
        show_generator()
    else:
        show_login()


if __name__ == "__main__":
    main()
