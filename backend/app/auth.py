from fastapi import Cookie, Header, HTTPException, Request
from .config import SESSION_COOKIE_NAME, CSRF_COOKIE_NAME, SESSION_TTL_SECONDS
from .db import get_session, touch_session


def get_current_session(request: Request):
    sid = request.cookies.get(SESSION_COOKIE_NAME)
    sess = get_session(sid)
    if not sess:
        raise HTTPException(status_code=401, detail="Authentication required.")
    touch_session(sess["id"], SESSION_TTL_SECONDS)
    return sess


def require_csrf(request: Request):
    # CSRF double-submit: cookie + header must match for unsafe methods
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    cookie = request.cookies.get(CSRF_COOKIE_NAME)
    header = request.headers.get("X-CSRF-Token")
    if not cookie or not header or cookie != header:
        raise HTTPException(status_code=403, detail="Invalid CSRF token.")


def require_admin(session: dict):
    from sqlgen.auth import get_user
    user = get_user(session["username"])
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user
