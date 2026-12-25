import os
from contextlib import asynccontextmanager
from pathlib import Path
import time
from collections import defaultdict, deque
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import JSONResponse, FileResponse

from .config import FRONTEND_ORIGIN, ROOT
from .db import init_web_db
from .routes.api import router

# Ensure sqlgen db uses repo root CWD for relative users.db unless overridden.
DB_CWD = os.environ.get("APP_DB_CWD", str(ROOT))
os.chdir(DB_CWD)

@asynccontextmanager
async def lifespan(app: FastAPI):
    os.chdir(DB_CWD)
    init_web_db()
    yield

app = FastAPI(title="AI SQL Generator API", version="1.0.0", lifespan=lifespan)

def _cors_origins():
    origins = [o.strip() for o in FRONTEND_ORIGIN.split(",") if o.strip()]
    # Local dev origins only when not explicitly in production mode.
    if os.environ.get("APP_ENV", "").lower() != "production":
        for o in ["http://localhost:5173", "http://127.0.0.1:5173"]:
            if o not in origins:
                origins.append(o)
    return origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)

_RATE = defaultdict(deque)  # ip -> timestamps
_RATE_LIMIT = int(os.environ.get('RATE_LIMIT_PER_MINUTE', '120'))
_MAX_BODY_BYTES = int(os.environ.get('MAX_BODY_BYTES', '1000000'))
# Trusted proxy hops: 0 = do not trust forwarded headers (default, safest).
# Set to 1 when behind a single trusted reverse proxy (e.g. Render) so the
# right-most X-Forwarded-For entry before the proxy is used.
_TRUSTED_PROXY_HOPS = int(os.environ.get('TRUSTED_PROXY_HOPS', '0'))


def _client_ip(request: Request) -> str:
    # Never blindly trust left-most XFF (spoofable by client).
    if _TRUSTED_PROXY_HOPS > 0:
        xff = request.headers.get('x-forwarded-for', '')
        parts = [p.strip() for p in xff.split(',') if p.strip()]
        if parts:
            # Use the client IP as seen by the trusted proxy chain:
            # remove trusted proxy hops from the right, take the resulting right-most.
            idx = max(0, len(parts) - _TRUSTED_PROXY_HOPS)
            return parts[idx] or 'unknown'
    return (request.client.host if request.client else 'unknown') or 'unknown'

@app.middleware("http")
async def limit_body_and_rate(request: Request, call_next):
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > _MAX_BODY_BYTES:
        return JSONResponse({"detail":"Request too large."}, status_code=413)

    # Enforce size even when content-length is missing/chunked.
    if request.method in ("POST", "PUT", "PATCH"):
        body = b""
        async for chunk in request.stream():
            body += chunk
            if len(body) > _MAX_BODY_BYTES:
                return JSONResponse({"detail":"Request too large."}, status_code=413)
        # replay body for downstream
        received = False
        async def receive():
            nonlocal received
            if received:
                return {"type": "http.request", "body": b"", "more_body": False}
            received = True
            return {"type": "http.request", "body": body, "more_body": False}
        request._receive = receive
        request._body = body
        request._stream_consumed = False

    ip = _client_ip(request)
    now = time.time()
    q = _RATE[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= _RATE_LIMIT:
        return JSONResponse({"detail":"Too many requests. Please slow down."}, status_code=429)
    q.append(now)
    return await call_next(request)

app.include_router(router, prefix="/api")

# Optional single-origin static frontend serving (production/Render).
# If FRONTEND_DIST is set (or default exists), serve built React app.
FRONTEND_DIST = Path(os.environ.get("FRONTEND_DIST", str(ROOT / "frontend" / "dist")))

if FRONTEND_DIST.is_dir():
    assets = FRONTEND_DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str, request: Request):
        # Never interfere with API routes.
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse({"detail": "Not found"}, status_code=404)
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file() and FRONTEND_DIST in candidate.resolve().parents:
            return FileResponse(str(candidate))
        index = FRONTEND_DIST / "index.html"
        if index.is_file():
            return FileResponse(str(index))
        return JSONResponse({"detail": "Frontend build not found"}, status_code=404)
