import os
import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

def database_path():
    return Path(os.getenv("UB_DATABASE_PATH", DATA_DIR / "unibuddies.db"))

def uploads_dir():
    return Path(os.getenv("UB_UPLOADS_DIR", DATA_DIR / "uploads"))

def connect():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS resources (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
          subject TEXT NOT NULL DEFAULT '', institution TEXT NOT NULL DEFAULT '',
          course TEXT NOT NULL DEFAULT '', semester TEXT NOT NULL DEFAULT '',
          source_channel TEXT NOT NULL DEFAULT 'manual',
          original_url TEXT NOT NULL DEFAULT '', file_name TEXT NOT NULL DEFAULT '',
          stored_name TEXT NOT NULL DEFAULT '', mime_type TEXT NOT NULL DEFAULT '',
          size_bytes INTEGER NOT NULL DEFAULT 0, sha256 TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("CREATE INDEX IF NOT EXISTS idx_resources_subject ON resources(subject)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_resources_institution ON resources(institution)")

def row_to_dict(row):
    return dict(row)
