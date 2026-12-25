"""Copy data from a SQLite DB to a PostgreSQL DB (disposable/target).

Safe by default: does not delete source. Target tables must be empty or compatible.
Usage:
  SQLITE_PATH=/path/to/users.db DATABASE_URL=postgresql://... python scripts/migrate_sqlite_to_postgres.py
"""
import os, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def main():
    sqlite_path = os.environ.get('SQLITE_PATH') or 'users.db'
    db_url = os.environ.get('DATABASE_URL')
    if not db_url or not (db_url.startswith('postgres://') or db_url.startswith('postgresql://')):
        raise SystemExit('DATABASE_URL (postgres) is required')
    import psycopg
    src = sqlite3.connect(sqlite_path)
    src.row_factory = sqlite3.Row
    dst = psycopg.connect(db_url)
    # ensure schema exists
    os.environ.setdefault('DATABASE_URL', db_url)
    from sqlgen import db as sdb
    sdb.init_db()
    tables = ['users','generation_usage','history','favourites','user_settings','revisions','web_sessions']
    for table in tables:
        try:
            rows = src.execute(f'SELECT * FROM {table}').fetchall()
        except Exception:
            continue
        if not rows:
            continue
        cols = rows[0].keys()
        col_list = ','.join(cols)
        placeholders = ','.join(['%s']*len(cols))
        # clear target table for idempotent migration into fresh DB
        dst.execute(f'DELETE FROM {table}')
        for row in rows:
            dst.execute(f'INSERT INTO {table} ({col_list}) VALUES ({placeholders})', tuple(row[c] for c in cols))
        # reset sequences
        if 'id' in cols:
            try:
                dst.execute(f"SELECT setval(pg_get_serial_sequence('{table}','id'), COALESCE((SELECT MAX(id) FROM {table}),1))")
            except Exception:
                pass
    dst.commit()
    src.close(); dst.close()
    print('migration complete')

if __name__ == '__main__':
    main()
