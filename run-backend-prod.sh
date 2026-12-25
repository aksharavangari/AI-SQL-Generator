#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

# Required in production:
#   APP_ENV=production
#   FRONTEND_ORIGIN=https://your-frontend.example
#   DATABASE_URL=postgresql://...
#   GEMINI_API_KEY=... (or use secrets manager)
#   COOKIE_SECURE=true (auto in APP_ENV=production)
# Optional:
#   TRUSTED_PROXY_HOPS=1 (set only when behind one trusted reverse proxy; default 0 = do not trust XFF)
#   GENERATION_DAILY_LIMIT=20 (recommended finite positive limit for public deployments)
#   RATE_LIMIT_PER_MINUTE=120
#   MAX_BODY_BYTES=1000000

exec "$ROOT/.venv/bin/python" -m uvicorn backend.app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
