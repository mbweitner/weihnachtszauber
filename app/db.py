import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATA_DIR = Path(os.environ.get("WZ_DATA", "data")).resolve()
AUDIO_DIR = DATA_DIR / "audio"
DB_PATH = DATA_DIR / "weihnachtszauber.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sounds(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  filename TEXT UNIQUE NOT NULL,
  kind TEXT NOT NULL, name TEXT, number INTEGER, label TEXT NOT NULL,
  created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS tags(
  token TEXT PRIMARY KEY,
  sound_id INTEGER REFERENCES sounds(id) ON DELETE SET NULL,
  note TEXT DEFAULT '',
  created TEXT DEFAULT CURRENT_TIMESTAMP,
  written_at TEXT, locked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS plays(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  token TEXT NOT NULL, sound_id INTEGER, via TEXT,
  ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
"""


def init():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.executescript(SCHEMA)


@contextmanager
def db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


DEFAULTS = {"base_url": "", "output": "handy", "player": "auto", "mode": "verteilt"}


def get_settings(c):
    s = dict(DEFAULTS)
    s.update({r["key"]: r["value"] for r in c.execute("SELECT * FROM settings")})
    return s


def set_setting(c, key, value):
    c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
