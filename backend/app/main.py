import os
from contextlib import asynccontextmanager
from pathlib import Path
import time
from collections import defaultdict, deque
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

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

origins = [o.strip() for o in FRONTEND_ORIGIN.split(",") if o.strip()]
# Allow local dev origins by default.
for o in ["http://localhost:5173", "http://127.0.0.1:5173"]:
    if o not in origins:
        origins.append(o)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_RATE = defaultdict(deque)  # ip -> timestamps
_RATE_LIMIT = int(os.environ.get('RATE_LIMIT_PER_MINUTE', '120'))

@app.middleware("http")
async def limit_body_and_rate(request: Request, call_next):
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > 1_000_000:
        return JSONResponse({"detail":"Request too large."}, status_code=413)
    ip = (request.client.host if request.client else 'unknown') or 'unknown'
    now = time.time()
    q = _RATE[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= _RATE_LIMIT:
        return JSONResponse({"detail":"Too many requests. Please slow down."}, status_code=429)
    q.append(now)
    return await call_next(request)

app.include_router(router, prefix="/api")
