import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)

APP_ENV = env("APP_ENV", "development")
FRONTEND_ORIGIN = env("FRONTEND_ORIGIN", "http://localhost:5173")
COOKIE_SECURE = env("COOKIE_SECURE", "false").lower() == "true" or APP_ENV == "production"
COOKIE_SAMESITE = env("COOKIE_SAMESITE", "lax").lower()
SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", "sqlgen_session")
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", "sqlgen_csrf")
SESSION_TTL_SECONDS = int(env("SESSION_TTL_SECONDS", str(60 * 60 * 24 * 7)))
DATABASE_URL = env("DATABASE_URL", "")
SQLITE_PATH = env("SQLITE_PATH", str(ROOT / "users.db"))
