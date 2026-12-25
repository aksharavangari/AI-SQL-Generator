# AI SQL & Python Query Generator

Turn a plain-English request into SQL, Microsoft SQL Server (T-SQL),
MySQL, PostgreSQL, SQLite, or Python code. This Streamlit app sends the
request to Google Gemini and displays its response for review. It never
executes the generated code or connects to your SQL Server.

## Features

| Category | Capability |
|---|---|
| **Code Generation** | 6 dialects: SQL, T-SQL, MySQL, PostgreSQL, SQLite, Python |
| **Schema-aware Generation** | Paste `CREATE TABLE` statements; queries use your real tables/columns |
| **Code Explainer** | Beginner-friendly or technical walkthroughs of SQL/Python |
| **Error Debugger** | Paste broken code + error message → corrected code + explanations |
| **Optimizer** | Static analysis: potential issues, index suggestions, readability improvements |
| **History** | Searchable, filterable log of all your generations with restore |
| **Favourites** | Save, copy, download, and restore snippets |
| **Dashboard** | Per-user stats: totals, by dialect/operation, recent activity, quota |
| **Settings** | Dark/light theme, history toggle, explanation style, data wipe |
| **Security** | PBKDF2-HMAC-SHA256 (600k), per-account rate limits, session timeout, quota |
| **Admin** | Optional local admin panel (env-configured, legacy rows ignored) |

## Quick start

```sh
# Python 3.11+ recommended
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501`, register an account, and sign in.

## Enable code generation (one-time local setup)

The app reads `GEMINI_API_KEY` from the **process environment** or from
**Streamlit secrets** (server-side). The key is never displayed, logged, or
stored in browser storage.

### Option A — local secrets file (recommended for local use)

Create `.streamlit/secrets.toml` (this path is gitignored):

```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

Then start the app normally:

```sh
python -m streamlit run app.py --server.address 127.0.0.1
```

### Option B — environment variable

```sh
python -c "import os, getpass, subprocess, sys; os.environ['GEMINI_API_KEY']=getpass.getpass('Gemini key: '); subprocess.run([sys.executable,'-m','streamlit','run','app.py','--server.address','127.0.0.1'], check=True)"
```

### Deployment

Set `GEMINI_API_KEY` as a platform secret/environment variable in your hosting
environment (do not commit it to source control).

The app uses the Google Gen AI SDK. Default model: `gemini-3.5-flash-lite`.
Set `GEMINI_MODEL` to choose another model available to your account.
**Requests may use your paid quota.** Only send data you can share with Google.
Review generated code before running it elsewhere.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | *(required for generation)* | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model name |
| `GEMINI_BASE_URL` | *(Google default)* | Override endpoint (for local mock testing) |
| `GEMINI_TIMEOUT_SECONDS` | `30` | Request timeout |
| `APP_ADMIN_PASSWORD` | *(unset → admin disabled)* | Password for `admin` login |
| `LOGIN_MAX_ATTEMPTS` | `5` | Failed logins before lockout |
| `LOGIN_LOCKOUT_SECONDS` | `300` | Lockout window |
| `SESSION_TIMEOUT_SECONDS` | `1800` | Inactivity timeout (0 = never) |
| `REGISTRATION_ENABLED` | `true` | Allow new accounts |
| `REGISTRATION_MIN_PASSWORD_LENGTH` | `8` | Minimum password length |
| `GENERATION_DAILY_LIMIT` | `0` (unlimited) | Generations per user per day |
| `GENERATION_MAX_INPUT_CHARS` | `4000` | Prompt length limit |
| `SCHEMA_MAX_INPUT_CHARS` | `8000` | Schema input length limit |
| `CODE_MAX_INPUT_CHARS` | `8000` | Code input length limit (explain/debug/optimize) |
| `DEFAULT_THEME` | `light` | Initial UI theme |

All values are read **at call time** — no restart needed when changed.

## Architecture

```
sqlgen/
├── config.py          # environment configuration (call-time reads)
├── db.py              # SQLite connection + additive migrations
├── auth.py            # password hashing, registration, login, rate limiting
├── session.py         # inactivity timeout
├── quota.py           # per-user daily generation limits (atomic)
├── validation.py      # input validation, schema parsing, mismatch detection
├── examples.py        # example prompts & sample schemas
├── store.py           # history, favourites, settings, dashboard stats
├── ai/
│   ├── prompts.py     # prompt builders (one per operation)
│   ├── client.py      # hardened Gemini client (timeout, retries, error mapping)
│   └── operations.py  # explain / correct / optimize wrappers
└── ui/
    ├── theme.py       # light/dark CSS, typography, responsive, accessibility
    ├── components.py  # shared widgets (copy, download, quota, operation runner)
    ├── shell.py       # sidebar navigation + page routing
    └── pages/         # one module per view
```

`app.py` remains the Streamlit entry point and a **backward-compatible façade**:
every symbol that existed before Phase 3 is re-exported so existing callers
and tests keep working unchanged.

## Testing

### Default suite (no network, no paid calls)
```sh
.venv/bin/python -m pytest tests/ -q
# 158 tests, ~23s
```

### End-to-end browser tests (Playwright + local mock Gemini)
```sh
E2E_SCREENSHOT_DIR=/tmp/screenshots .venv/bin/python -m pytest tests/test_e2e.py -m e2e -q
# 3 tests, ~20s, requires Chromium
```

### Live API tests (opt-in, **may incur cost**)
```sh
RUN_API_TESTS=1 GEMINI_API_KEY=your-key .venv/bin/python -m pytest tests/ -m api -q
# 2 tests, exercises real Gemini endpoint
```

### Dependency security audit
```sh
.venv/bin/pip-audit -r requirements.txt
```

## Screenshots

| View | Description |
|---|---|
| Login / Register | Clean authentication with rate-limit feedback |
| Dashboard | Per-user statistics derived from stored data |
| Code Generator | 6 dialects, examples, optional schema panel, persisted output |
| Schema Assistant | Parse & preview DDL, then hand off to Generator |
| Code Explainer | Beginner/technical styles, downloadable Markdown |
| Error Debugger | Paste code + error → corrected code + change list |
| Optimizer | Static analysis with explicit assumptions |
| History | Searchable, filterable, restorable, deletable |
| Favourites | Saved snippets with copy/download/restore |
| Settings | Theme, history toggle, explanation style, danger zone |

![Dashboard screenshot](docs/dashboard.png) *(add screenshots to `docs/`)*

## Limitations (honest)

* **No code execution** — the app never runs generated SQL or Python.
* **No database connections** — schema-aware generation only parses your
  pasted DDL; it cannot introspect a live database.
* **Static analysis only** — the Optimizer and mismatch detection are
  conservative text-level checks. They can miss complex semantic issues
  and may flag false positives. Always review before deploying.
* **In-memory rate limits** — login lockout resets on process restart and
  is per-worker under multi-process deployments (single-process demo).
* **Single SQLite file** — not horizontally scalable; intended for local
  or single-instance demo use.
* **Pillow CVE-2026-137940** — transitive dependency via Streamlit 1.69.
  The vulnerability requires crafted TIFF images and ImageMath divide/modulo;
  this app does not process images, so impact is negligible.
* **API key in process env** — the app reads `GEMINI_API_KEY` directly.
  It never writes it to disk, logs, session state, or the database.
* **Admin password compared unstripped** — trailing whitespace in
  `APP_ADMIN_PASSWORD` becomes part of the password (baseline behaviour).

## Extending

* **Add a dialect**: append to `EXAMPLES` in `sqlgen/examples.py` and the
  `HIGHLIGHT_LANGUAGE` mapping.
* **Add an AI operation**: write a prompt builder in `sqlgen/ai/prompts.py`,
  a wrapper in `sqlgen/ai/operations.py`, and a page in `sqlgen/ui/pages/`.
* **Persist to another DB**: replace `sqlgen/db.get_db()` and the
  `CREATE TABLE` statements in `sqlgen/db.init_db()`; the rest of the
  package uses the connection helper only.
* **Custom theme**: edit the `DARK`/`LIGHT` palettes in `sqlgen/ui/theme.py`
  (contrast assertions in `tests/test_theme.py` will catch regressions).

## Project structure (key files)

```
AI-SQL-Generator/
├── app.py                      # Streamlit entry point (façade)
├── requirements.txt            # runtime deps
├── requirements-dev.txt        # pytest, playwright
├── pytest.ini                 # markers: api, e2e
├── sqlgen/                    # application package (Phase 3+)
│   ├── __init__.py
│   ├── config.py
│   ├── db.py
│   ├── auth.py
│   ├── session.py
│   ├── quota.py
│   ├── validation.py
│   ├── examples.py
│   ├── store.py
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── prompts.py
│   │   ├── client.py
│   │   └── operations.py
│   └── ui/
│       ├── __init__.py
│       ├── theme.py
│       ├── components.py
│       ├── shell.py
│       └── pages/
│           ├── __init__.py
│           ├── login.py
│           ├── generator.py
│           ├── schema_assistant.py
│           ├── explainer.py
│           ├── debugger.py
│           ├── optimizer.py
│           ├── dashboard.py
│           ├── history.py
│           ├── favourites.py
│           └── settings.py
├── tests/
│   ├── conftest.py            # isolated DB, clean env, local_gemini
│   ├── test_auth.py           # 19
│   ├── test_security.py       # 17
│   ├── test_generation.py     # 15
│   ├── test_ui.py             # 28
│   ├── test_e2e.py            # 3 (Playwright)
│   ├── test_api_live.py       # 2 (opt-in)
│   ├── test_validation.py     # 21
│   ├── test_ai_operations.py  # 26
│   ├── test_store.py          # 22
│   └── test_theme.py          # 8
└── README.md
```

## License

MIT — see `LICENSE` (add one if you publish).

## Author

Akshara Vangari
## Full-stack (React + FastAPI) local run

```bash
./run-local.sh
```

- Backend: `http://127.0.0.1:8000/api/health`
- Frontend: `http://127.0.0.1:5173`

The script loads `.env` if present (never commit secrets). Gemini key is read server-side from
`GEMINI_API_KEY` env var or `.streamlit/secrets.toml` (gitignored). Default DB is local SQLite (`users.db`).

## PostgreSQL (optional, deployment-oriented)

Set `DATABASE_URL=postgresql://user:pass@host:5432/dbname` before starting backend. The app initializes schema on startup.
For safe migration from SQLite to PostgreSQL (disposable/target DB), use:

```bash
SQLITE_PATH=/path/to/users.db DATABASE_URL=postgresql://... .venv/bin/python scripts/migrate_sqlite_to_postgres.py
```

Migration copies data without deleting the source DB. Verify counts/hashes on disposable target before any cutover.

## Free-tier deployment notes (prepare only)

- Frontend can be built (`cd frontend && npm run build`) and hosted on a static host; backend needs a Python host with HTTPS.
- Use managed Postgres for persistence; SQLite files on ephemeral free tiers may be lost on restart.
- Set secrets as environment variables (`GEMINI_API_KEY`, `DATABASE_URL`, session/CORS settings). Never commit `.env`/secrets.
- Free tiers may sleep/cold-start and have Gemini/API quota limits; validate before public use.
