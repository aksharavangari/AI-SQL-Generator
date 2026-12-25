# AI SQL & Python Code Generator

A full-stack developer workspace for generating, explaining, debugging, optimizing, and validating SQL and Python code using Google Gemini.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Render-46E3B7?style=for-the-badge&logo=render&logoColor=white)](https://ai-sql-generator-phuf.onrender.com)
[![React](https://img.shields.io/badge/React-19-20232A?style=flat-square&logo=react)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Ready-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Gemini API](https://img.shields.io/badge/Google-Gemini%20API-4285F4?style=flat-square&logo=google&logoColor=white)](https://ai.google.dev/)

**Live demo:** https://ai-sql-generator-phuf.onrender.com

> Current application: **React + FastAPI** (single-origin build served by FastAPI).
> Legacy implementation: the original **Streamlit** app is preserved in `app.py` / `sqlgen/ui/` for reference and local legacy runs.

## Overview

AI SQL & Python Code Generator helps developers turn plain-English requests into database queries and Python code, then review and improve that code with explanation, debugging, optimization, validation, and schema-aware tools. The current version uses a React frontend and FastAPI backend, with SQLite for local use and PostgreSQL support for deployment.

Generated SQL and Python code are **never automatically executed**.

## Key Features

- **Code generation** for SQL dialects and Python from natural-language prompts
- **Schema-aware generation** using pasted `CREATE TABLE` statements
- **AI explanation** (beginner/technical styles) for SQL and Python code
- **AI debugging** with corrected code and change notes
- **AI optimization** with static/performance suggestions
- **Code validation** and SQL safety analysis
- **SQL dialect conversion** (e.g., SQL/MySQL/PostgreSQL/SQLite/T-SQL)
- **ER diagram visualization** from schema input (Mermaid)
- **AI test case generation** and follow-up code assistant
- **Authentication** (register/login/logout), protected routes, and user settings
- **Dashboard, history, and favourites** for saved work
- **Responsive UI** with light/dark theme support and Monaco editor (with mobile fallback)

## Supported Languages / Dialects

- SQL
- Microsoft SQL Server (T-SQL)
- MySQL
- PostgreSQL
- SQLite
- Python

## System Architecture

```mermaid
flowchart LR
    U[User Browser] --> FE[React + TypeScript Frontend]
    FE -->|/api requests + cookies/CSRF| API[FastAPI Backend]
    API --> AUTH[Auth / Sessions / Quotas]
    API --> SVC[SQLGen Services]
    SVC --> VAL[Validation / SQL Safety / Conversion / ER]
    SVC --> AI[Gemini API Client]
    API --> DB[(SQLite local / PostgreSQL production)]
    AI --> G[Google Gemini]
```

## Technology Stack

### Frontend
- React 19 + TypeScript
- Vite
- Tailwind CSS
- React Router
- Monaco Editor (`@monaco-editor/react`)
- Lucide icons

### Backend
- FastAPI
- Pydantic
- Python `sqlgen` service modules (prompting, validation, conversion, ER, auth, quotas, storage)
- Google Gen AI SDK (`google-genai`)

### Database / Storage
- SQLite (local/default)
- PostgreSQL (deployment-ready path via `DATABASE_URL`)
- Migration script: `scripts/migrate_sqlite_to_postgres.py`

### AI
- Google Gemini API (server-side only)
- Configurable model via `GEMINI_MODEL`

## Project Structure

```text
AI-SQL-Generator/
├── frontend/                  # React + TypeScript app (Vite)
│   ├── src/pages/             # Dashboard, Generator, Schema, Validator, etc.
│   ├── src/components/        # Layout/editor/shared UI
│   └── src/api.ts             # API client
├── backend/                   # FastAPI app
│   └── app/
│       ├── main.py            # API app, middleware, SPA static serving
│       ├── routes/api.py      # REST endpoints
│       ├── db.py              # Web sessions / DB init
│       └── config.py          # Environment config
├── sqlgen/                    # Core business logic (shared by backends)
│   ├── ai/                    # Gemini client + prompts + operations
│   ├── ui/                    # Legacy Streamlit UI (preserved)
│   ├── auth.py                # Auth/password hashing
│   ├── store.py               # History/favourites/settings/revisions
│   ├── validator.py           # Code validation / SQL safety
│   ├── converter.py           # SQL dialect conversion
│   └── er.py                  # ER/Mermaid generation
├── scripts/
│   └── migrate_sqlite_to_postgres.py
├── tests/                     # Pytest suite (API/unit/e2e/visual)
├── app.py                     # Legacy Streamlit entry point
├── run-local.sh               # Local full-stack dev runner
├── run-backend-prod.sh        # Production backend start helper
├── requirements.txt           # Legacy/Streamlit dependencies
├── requirements-backend.txt   # Backend runtime dependencies
└── README.md
```

## Local Setup (Current React + FastAPI App)

### Prerequisites
- Python 3.11+ (recommended)
- Node.js + npm

### 1. Install backend dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-backend.txt
```

For the legacy Streamlit app instead:

```bash
pip install -r requirements.txt
```

### 2. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 3. Configure environment (placeholders only)

Create a local `.env` (do not commit) or export environment variables:

```bash
# Required for AI features
GEMINI_API_KEY=your_gemini_api_key_here

# Optional
GEMINI_MODEL=gemini-3.5-flash-lite
GENERATION_DAILY_LIMIT=20
APP_ENV=development
FRONTEND_ORIGIN=http://localhost:5173
COOKIE_SECURE=false
TRUSTED_PROXY_HOPS=0
RATE_LIMIT_PER_MINUTE=120
MAX_BODY_BYTES=1000000
```

You can also use a local `.streamlit/secrets.toml` (gitignored) for `GEMINI_API_KEY` compatibility with the legacy/local flow.

### 4. Run locally

```bash
./run-local.sh
```

- Frontend: http://127.0.0.1:5173
- Backend health: http://127.0.0.1:8000/api/health

Legacy Streamlit app (preserved):

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

## Environment Variables

| Variable | Purpose | Example / Default |
|---|---|---|
| `GEMINI_API_KEY` | Gemini API key (server-side only) | `your_gemini_api_key_here` |
| `GEMINI_MODEL` | Gemini model name | `gemini-3.5-flash-lite` |
| `GEMINI_TIMEOUT_SECONDS` | Gemini request timeout | `30` |
| `DATABASE_URL` | PostgreSQL connection string (optional) | `postgresql://user:password@host:5432/dbname` |
| `SQLITE_PATH` | Local SQLite path | `users.db` |
| `APP_ENV` | Environment mode | `development` / `production` |
| `FRONTEND_ORIGIN` | Allowed frontend origin (CORS) | `http://localhost:5173` |
| `COOKIE_SECURE` | Secure cookies (auto-true in production) | `false` / `true` |
| `COOKIE_SAMESITE` | Session cookie SameSite policy | `lax` |
| `SESSION_TTL_SECONDS` | Session lifetime | `604800` |
| `TRUSTED_PROXY_HOPS` | Trusted proxy hops for client IP parsing (`0` = ignore XFF) | `0` |
| `GENERATION_DAILY_LIMIT` | Per-user daily AI generation limit (`0` = unlimited) | `20` recommended for public use |
| `RATE_LIMIT_PER_MINUTE` | Basic per-IP request limit | `120` |
| `MAX_BODY_BYTES` | Max request body size | `1000000` |
| `APP_DB_CWD` | Working dir for DB resolution (local/testing) | project root |

## Deployment (Render + Neon)

The live demo is deployed as a single-origin web service:

- **Render** hosts the FastAPI service and serves the built React frontend.
- **Neon** provides persistent PostgreSQL.

Typical production setup:

- Build command: `pip install -r requirements-backend.txt && cd frontend && npm ci && npm run build`
- Start command: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
- Set `APP_ENV=production`, `DATABASE_URL`, `GEMINI_API_KEY`, `FRONTEND_ORIGIN`, and a finite `GENERATION_DAILY_LIMIT`.

For a safe SQLite -> PostgreSQL copy (disposable verification first):

```bash
SQLITE_PATH=/path/to/source.db DATABASE_URL=postgresql://... python scripts/migrate_sqlite_to_postgres.py
```

The migration script copies data to the target database and does not delete the source database.

## Testing and Verification (Current Evidence)

Local/CI-style checks used in this workspace:

- Python tests (default): `183 passed, 12 deselected, 1 warning`
- Targeted API/Postgres tests: `7 passed, 1 warning` (includes disposable real PostgreSQL integration test)
- Frontend tests (Vitest/RTL): `2 files, 3 tests passed`
- Frontend build: passed
- Frontend typecheck: passed
- Backend-only production dependency audit (`requirements-backend.txt`): no known vulnerabilities found

Note: one legacy Streamlit e2e/visual test has a known timeout in headless runs (`test_persistent_global_theme`); it is not weakened.

## Security Controls and Known Limitations

### Security controls
- Server-side Gemini API key handling (not exposed to browser)
- Password hashing with PBKDF2-HMAC-SHA256
- Session cookies (HttpOnly) + CSRF protection on mutating requests
- Server-side auth/role/ownership checks
- Basic per-IP rate limiting and request body size limits
- Trusted-proxy hop setting for XFF handling (default ignores forwarded headers)
- CORS origin configuration

### Known limitations
- Generated SQL/Python code is not executed or sandbox-run by the app (by design).
- AI output may be incorrect; users should review before use.
- Free-tier hosting/database plans may have sleep/cold starts, quotas, or expiry/limits (verify provider terms before production use).
- Rate limiting is in-memory (single-process) and not distributed.
- Full browser/device matrix and some end-to-end workflow coverage are still limited.
- The legacy Streamlit dependency path is separate from the backend production runtime.

## Legacy Streamlit Version

The original Streamlit implementation remains in this repository (`app.py`, `sqlgen/ui/`) for compatibility/reference. The actively deployed application is the React + FastAPI version.

## License

No license file is currently included in this repository.
