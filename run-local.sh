#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

# Load local env vars if present (never commit secrets). Secrets can also be
# provided via environment or .streamlit/secrets.toml (gitignored).
if [ -f "$ROOT/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$ROOT/.env"
  set +a
fi

# Backend (FastAPI) - uses existing users.db in repo root unless APP_DB_CWD/SQLITE_PATH set
("$ROOT/.venv/bin/python" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

# Frontend (Vite dev server with /api proxy to backend)
(cd "$ROOT/frontend" && npm run dev -- --host 127.0.0.1 --port 5173) &
FRONT_PID=$!

cleanup() { kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "Backend:  http://127.0.0.1:8000/api/health"
echo "Frontend: http://127.0.0.1:5173"
wait
