import os
import time
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from ..config import SESSION_COOKIE_NAME, CSRF_COOKIE_NAME, COOKIE_SECURE, COOKIE_SAMESITE, SESSION_TTL_SECONDS
from ..db import create_session, delete_session, get_session, touch_session
from ..auth import get_current_session, require_csrf, require_admin
from .. import schemas

# sqlgen imports
from sqlgen import auth as sauth, config as sconfig, store, quota, validation, examples
from sqlgen.ai.client import generate_code, call_model
from sqlgen.ai.prompts import build_explain_prompt, build_correct_prompt, build_optimize_prompt, build_test_prompt, build_followup_prompt
from sqlgen.validator import validate_code, analyze_sql_safety
from sqlgen.converter import convert_sql
from sqlgen.diffutil import unified_diff

import threading
router = APIRouter()
_AI_SEMAPHORE = threading.Semaphore(int(os.environ.get('AI_MAX_CONCURRENCY', '2')))

def _ai_slot():
    acquired = _AI_SEMAPHORE.acquire(timeout=15)
    if not acquired:
        raise HTTPException(status_code=429, detail='AI service is busy. Please try again shortly.')
def _ai_slot_release():
    try:
        _AI_SEMAPHORE.release()
    except Exception:
        pass


def _cookie_kwargs():
    return dict(httponly=True, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE, path="/")


def _set_session_cookies(response: Response, sess: dict):
    response.set_cookie(SESSION_COOKIE_NAME, sess["id"], max_age=SESSION_TTL_SECONDS, **_cookie_kwargs())
    # CSRF token must be readable by JS (not httponly) for double-submit pattern
    response.set_cookie(CSRF_COOKIE_NAME, sess["csrf_token"], max_age=SESSION_TTL_SECONDS,
                        httponly=False, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE, path="/")


def _clear_session_cookies(response: Response):
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")


def _user_payload(username: str):
    user = sauth.get_user(username)
    if not user:
        return None
    settings = store.get_settings(username)
    return {
        "username": user["username"],
        "role": user["role"],
        "settings": settings,
    }


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/config")
def public_config():
    return {
        "ai_configured": bool(sconfig.gemini_api_key()),
        "registration_enabled": sconfig.registration_enabled(),
        "dialects": examples.DIALECTS,
        "max_input_chars": sconfig.generation_max_input_chars(),
    }


@router.post("/auth/register")
def register(body: schemas.RegisterRequest, response: Response):
    ok, err = sauth.register_user(body.username, body.password)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    return {"ok": True, "message": "Account created. You can sign in now."}


@router.post("/auth/login")
def login(body: schemas.LoginRequest, request: Request, response: Response):
    username = body.username.strip()
    lock = sauth.login_lock_remaining(username)
    if lock > 0:
        raise HTTPException(status_code=429, detail=f"Too many failed attempts. Try again in {int(lock)+1} seconds.")
    user = sauth.login_user(username, body.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    sess = create_session(user[0], SESSION_TTL_SECONDS)
    _set_session_cookies(response, sess)
    return {"ok": True, "user": _user_payload(user[0])}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    require_csrf(request)
    sid = request.cookies.get(SESSION_COOKIE_NAME)
    if sid:
        delete_session(sid)
    _clear_session_cookies(response)
    return {"ok": True}


@router.get("/me")
def me(request: Request):
    sess = get_current_session(request)
    payload = _user_payload(sess["username"])
    if not payload:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return {"user": payload, "csrf_token": sess["csrf_token"]}


@router.get("/dashboard")
def dashboard(request: Request):
    sess = get_current_session(request)
    username = sess["username"]
    stats = store.dashboard_stats(username)
    # normalize recent
    recent = [{"operation": op, "language": lang, "prompt": prompt, "created_at": created_at}
              for op, lang, prompt, created_at in stats.get("recent", [])]
    stats["recent"] = recent
    remaining = quota.generation_remaining(username)
    limit = sconfig.generation_daily_limit()
    fav_rows = store.list_favourites(username)[:5]
    favs=[{"id":r[0],"title":r[1],"language":r[2],"code":r[3],"prompt":r[4],"created_at":r[5]} for r in fav_rows]
    return {"stats": stats, "quota": {"remaining": remaining, "limit": limit},
            "ai_configured": bool(sconfig.gemini_api_key()), "favourites": favs}


def _require_ai_and_quota(username: str, text: str):
    if not sconfig.gemini_api_key():
        raise HTTPException(status_code=503, detail="AI service is not available right now. Please try again later.")
    max_chars = sconfig.generation_max_input_chars()
    if len(text or "") > max_chars:
        raise HTTPException(status_code=400, detail=f"Input is too long (max {max_chars} characters).")
    remaining = quota.generation_remaining(username)
    if remaining is not None and not quota.record_generation(username):
        raise HTTPException(status_code=429, detail="Daily generation limit reached. Try again after midnight (local time).")
    return remaining


def _refund(username: str, remaining):
    if remaining is not None:
        quota.release_generation(username)


@router.post("/generate")
def generate(body: schemas.GenerateRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    schema = body.schema_text.strip() if body.schema_text else None
    schema_error = validation.validate_schema_input(schema)
    if schema_error:
        raise HTTPException(status_code=400, detail=schema_error)
    prompt_text = body.description.strip()
    if not prompt_text:
        raise HTTPException(status_code=400, detail="Please describe what you want the code to do.")
    remaining = _require_ai_and_quota(username, prompt_text + (schema or ""))
    try:
        code = generate_code(sconfig.gemini_api_key(), body.language, prompt_text, schema=schema)
    except Exception as e:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail=str(e))
    if not code:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail="The model returned no code. Try rephrasing your request.")
    store.save_history(username, "generate", body.language, prompt_text, code)
    return {"code": code, "language": body.language}


@router.post("/explain")
def explain(body: schemas.ExplainRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    remaining = _require_ai_and_quota(username, body.code)
    prompt = build_explain_prompt(body.code, body.language, style=body.style)
    try:
        out = call_model(sconfig.gemini_api_key(), prompt)
    except Exception as e:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail=str(e))
    if not out:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail="The model returned no result. Try again.")
    store.save_history(username, "explain", body.language, body.code[:500], out, input_code=body.code)
    return {"result": out}


@router.post("/correct")
def correct(body: schemas.CorrectRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    remaining = _require_ai_and_quota(username, body.code + (body.error_message or "") + (body.schema_text or ""))
    prompt = build_correct_prompt(body.code, body.language, error_message=body.error_message, schema=body.schema_text)
    try:
        out = call_model(sconfig.gemini_api_key(), prompt)
    except Exception as e:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail=str(e))
    if not out:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail="The model returned no result. Try again.")
    store.save_history(username, "correct", body.language, (body.error_message or "Fix requested"), out, input_code=body.code)
    return {"result": out}


@router.post("/optimize")
def optimize(body: schemas.OptimizeRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    remaining = _require_ai_and_quota(username, body.code + (body.schema_text or ""))
    prompt = build_optimize_prompt(body.code, body.language, schema=body.schema_text)
    try:
        out = call_model(sconfig.gemini_api_key(), prompt)
    except Exception as e:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail=str(e))
    if not out:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail="The model returned no result. Try again.")
    store.save_history(username, "optimize", body.language, "Optimization review", out, input_code=body.code)
    return {"result": out}


@router.post("/validate")
def validate_endpoint(body: schemas.ValidateRequest, request: Request):
    get_current_session(request)
    res = validate_code(body.code or "", body.language)
    return {
        "ok": res.ok,
        "dialect": res.dialect,
        "statement_count": res.statement_count,
        "normalized": res.normalized,
        "issues": [{"level": i.level, "message": i.message, "line": i.line, "column": i.column, "code": i.code} for i in res.issues],
    }


@router.post("/safety")
def safety_endpoint(body: schemas.SafetyRequest, request: Request):
    get_current_session(request)
    rep = analyze_sql_safety(body.code or "", body.language)
    return {
        "dialect": rep.dialect,
        "safe": rep.safe,
        "statement_count": rep.statement_count,
        "findings": [{"severity": f.severity, "message": f.message, "statement": f.statement, "recommendation": f.recommendation} for f in rep.findings],
    }


@router.post("/convert")
def convert_endpoint(body: schemas.ConvertRequest, request: Request):
    get_current_session(request)
    res = convert_sql(body.sql or "", body.source_language, body.target_language)
    return {"ok": res.ok, "source": res.source, "target": res.target, "converted": res.converted, "warnings": res.warnings, "errors": res.errors}


@router.post("/test-generate")
def test_generate(body: schemas.TestGenRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    remaining = _require_ai_and_quota(username, body.code)
    prompt = build_test_prompt(body.code, body.language, framework=body.framework)
    try:
        out = call_model(sconfig.gemini_api_key(), prompt)
    except Exception as e:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail=str(e))
    if not out:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail="The model returned no result. Try again.")
    store.save_history(username, "generate", body.language, f"[tests:{body.framework}] {body.code[:200]}", out, input_code=body.code)
    return {"code": out}


@router.post("/followup")
def followup(body: schemas.FollowupRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    remaining = _require_ai_and_quota(username, body.code + body.instruction)
    recent = store.list_revisions(username, limit=3)
    history = "\n".join([f"- {r['instruction']}" for r in recent])
    prompt = build_followup_prompt(body.code, body.language, body.instruction, history=history)
    try:
        out = call_model(sconfig.gemini_api_key(), prompt)
    except Exception as e:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail=str(e))
    if not out:
        _refund(username, remaining)
        raise HTTPException(status_code=502, detail="The model returned no result. Try again.")
    store.save_revision(username, body.language, body.instruction.strip(), body.code, out)
    store.save_history(username, "generate", body.language, f"[followup] {body.instruction.strip()}", out, input_code=body.code)
    return {"code": out, "diff": unified_diff(body.code, out, "original", "revised")}


@router.get("/history")
def history(request: Request, q: str = "", language: str = "", operation: str = ""):
    sess = get_current_session(request)
    rows = store.list_history(sess["username"], search=q or None, language=language or None, operation=operation or None, limit=200)
    items = []
    for r in rows:
        items.append({
            "id": r[0], "operation": r[1], "language": r[2], "prompt": r[3],
            "input_code": r[4], "output": r[5], "created_at": r[6],
        })
    return {"items": items}


@router.delete("/history/{entry_id}")
def delete_history(entry_id: int, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    store.delete_history(sess["username"], entry_id)
    return {"ok": True}


@router.post("/history/clear")
def clear_history(request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    n = store.clear_history(sess["username"])
    return {"ok": True, "deleted": n}


@router.get("/favourites")
def favourites(request: Request):
    sess = get_current_session(request)
    rows = store.list_favourites(sess["username"])
    items=[{"id":r[0],"title":r[1],"language":r[2],"code":r[3],"prompt":r[4],"created_at":r[5]} for r in rows]
    return {"items": items}


@router.post("/favourites")
def add_favourite(body: schemas.FavouriteRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    ok, err = store.add_favourite(sess["username"], body.title, body.language, body.code, prompt=body.prompt)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    return {"ok": True}


@router.delete("/favourites/{fav_id}")
def delete_favourite(fav_id: int, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    store.delete_favourite(sess["username"], fav_id)
    return {"ok": True}


@router.get("/settings")
def get_settings(request: Request):
    sess = get_current_session(request)
    return {"settings": store.get_settings(sess["username"])}


@router.post("/settings")
def update_settings(body: schemas.SettingsRequest, request: Request):
    require_csrf(request)
    sess = get_current_session(request)
    username = sess["username"]
    if body.history_enabled is not None:
        store.set_history_enabled(username, bool(body.history_enabled))
    if body.theme in ("light", "dark"):
        store.set_theme(username, body.theme)
    if body.explanation_style in ("beginner", "technical"):
        store.set_explanation_style(username, body.explanation_style)
    return {"settings": store.get_settings(username)}


@router.get("/schema/samples")
def schema_samples(request: Request):
    get_current_session(request)
    return {"samples": examples.SAMPLE_SCHEMAS}


@router.post("/schema/er")
def schema_er(body: schemas.ValidateRequest, request: Request):
    get_current_session(request)
    from sqlgen.er import render_er_svg
    from sqlgen import validation
    schema = body.code or ""
    err = validation.validate_schema_input(schema)
    if err:
        raise HTTPException(status_code=400, detail=err)
    tables = validation.parse_schema_tables(schema)
    relationships = validation.parse_foreign_keys(schema)
    svg = render_er_svg(schema)
    return {"tables": tables, "relationships": relationships, "svg": svg}


@router.get("/admin/users")
def admin_users(request: Request):
    sess = get_current_session(request)
    require_admin(sess)
    rows = sauth.get_all_users()
    users = [{"id": r[0], "username": r[1], "role": r[2]} for r in rows]
    return {"users": users}
