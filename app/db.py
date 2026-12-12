import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATA_DIR = Path(os.environ.get("WZ_DATA", "data")).resolve()
AUDIO_DIR = DATA_DIR / "audio"
ORIGINAL_DIR = DATA_DIR / "audio_original"  # Kopien vor dem Angleichen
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
CREATE TABLE IF NOT EXISTS scans(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  token TEXT NOT NULL, outcome TEXT, ua TEXT,
  ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS wand_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  payload TEXT, status TEXT, text TEXT,
  ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
"""


# Nachträgliche Spalten (Tabelle, Spalte, Definition) – werden bei jedem Start ergänzt, falls sie fehlen
MIGRATIONS = [
    ("tags", "gift", "TEXT DEFAULT ''"),
    ("tags", "recipient", "TEXT DEFAULT ''"),
    ("sounds", "normalized", "INTEGER DEFAULT 0"),  # Lautstärke angeglichen
    ("sounds", "sha1", "TEXT"),  # Prüfsumme zum Erkennen doppelter Dateien
    ("tags", "no", "INTEGER"),  # laufende Sticker-Nummer
    ("tags", "unlock_date", "TEXT"),  # Abspiel-Sperre: frühestens ab diesem Tag (YYYY-MM-DD)
]


def init():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.executescript(SCHEMA)
        for table, col, ddl in MIGRATIONS:
            if col not in {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
        # vorhandene Sticker ohne Nummer fortlaufend durchnummerieren
        nxt = c.execute("SELECT COALESCE(MAX(no),0) FROM tags").fetchone()[0]
        for r in c.execute("SELECT rowid FROM tags WHERE no IS NULL ORDER BY created, rowid").fetchall():
            nxt += 1
            c.execute("UPDATE tags SET no=? WHERE rowid=?", (nxt, r["rowid"]))


@contextmanager
def db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


DEFAULTS = {"base_url": "", "output": "handy", "player": "auto", "unlock_global": "", "test_mode": "", "greet_first": "", "server_mute": "", "quiet_from": "", "quiet_to": ""}


def get_settings(c):
    s = dict(DEFAULTS)
    s.update({r["key"]: r["value"] for r in c.execute("SELECT * FROM settings")})
    return s


def set_setting(c, key, value):
    c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
