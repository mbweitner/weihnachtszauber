"""Gemeinsame Helfer für main.py und die Funktions-Router (app/features/*)."""
import hashlib
import os
import re
import secrets
from datetime import date, datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates

from . import db as database
from .db import AUDIO_DIR, db
from .naming import KIND_TITLE, make_label, parse_filename, sort_key

HERE = Path(__file__).parent
templates = Jinja2Templates(directory=HERE / "templates")
TOOLS = []  # (url, icon, titel, beschreibung) – erscheinen auf der Startseite unter "Werkzeuge"


def register_tool(url, icon, title, text=""):
    TOOLS.append((url, icon, title, text))


def render(request, name, **ctx):
    with db() as c:
        ctx["settings"] = database.get_settings(c)
    return templates.TemplateResponse(request, name, ctx)


def base_url(request, settings):
    b = (settings.get("base_url") or "").strip().rstrip("/")
    if b:
        return b
    cur = str(request.base_url).rstrip("/")
    # Aufruf über localhost (z. B. die Android-App selbst): Sticker brauchen die Netzwerk-Adresse, nicht 127.0.0.1
    if request.url.hostname in ("localhost", "127.0.0.1", "::1"):
        from .main import lan_address
        return lan_address()
    return cur


def tag_url(request, settings, token):
    return f"{base_url(request, settings)}/t/{token}"


def sounds_sorted(c):
    return sorted(c.execute("SELECT * FROM sounds").fetchall(), key=sort_key)


def new_token(c):
    while True:
        t = secrets.token_urlsafe(6).replace("_", "x").replace("-", "y")
        if not c.execute("SELECT 1 FROM tags WHERE token=?", (t,)).fetchone():
            return t


def import_audio(c, filename, data: bytes, normalize=False):
    filename = Path(filename).name
    if not filename.lower().endswith((".mp3", ".wav", ".ogg", ".m4a")):
        return None
    safe = re.sub(r"[^\w.\-äöüÄÖÜß]", "_", filename)
    (AUDIO_DIR / safe).write_bytes(data)
    kind, name, num = parse_filename(filename)
    label = make_label(kind, name, num, filename)
    c.execute(
        "INSERT INTO sounds(filename,kind,name,number,label,sha1) VALUES(?,?,?,?,?,?) "
        "ON CONFLICT(filename) DO UPDATE SET kind=excluded.kind,name=excluded.name,number=excluded.number,label=excluded.label,sha1=excluded.sha1",
        (safe, kind, name, num, label, hashlib.sha1(data).hexdigest()))
    if normalize:
        from .features.lautstaerke import normalize_file
        if normalize_file(AUDIO_DIR / safe):
            c.execute("UPDATE sounds SET normalized=1 WHERE filename=?", (safe,))
    else:
        c.execute("UPDATE sounds SET normalized=0 WHERE filename=?", (safe,))
    return label


def tag_rows(c):
    return c.execute("""
        SELECT t.*, s.label AS sound_label, s.kind AS sound_kind,
               (SELECT COUNT(*) FROM plays p WHERE p.token=t.token) AS plays,
               (SELECT MAX(ts) FROM plays p WHERE p.token=t.token) AS last_played
        FROM tags t LEFT JOIN sounds s ON s.id=t.sound_id ORDER BY t.created DESC, t.rowid DESC""").fetchall()


def status(t):
    if t["plays"]:
        return "abgespielt"
    if t["sound_id"]:
        return "zugeordnet" if t["written_at"] else "zugeordnet (nicht geschrieben)"
    return "geschrieben" if t["written_at"] else "angelegt"


templates.env.globals["status"] = status
templates.env.globals["KIND_TITLE"] = KIND_TITLE


ANDROID = os.environ.get("WZ_ANDROID") == "1"  # läuft in der Android-App: kein mpv/ffplay, Ton immer im Handy


def output_for(request, settings):
    if ANDROID:
        return "handy"
    dev = request.cookies.get("wz_ausgabe")
    return dev if dev in ("handy", "server") else settings["output"]


templates.env.globals["tools"] = TOOLS
templates.env.globals["android"] = ANDROID


def today():
    return date.today()


def de_date(iso):
    try:
        return date.fromisoformat(iso).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        return iso or ""


def unlock_date(tag, settings):
    """Frühester Abspieltag: eigenes Datum des Stickers, sonst globales Datum, sonst None."""
    return (tag["unlock_date"] or settings.get("unlock_global") or None) if tag else None


def test_mode(settings):
    return settings.get("test_mode") == "1"


def is_locked(tag, settings):
    if test_mode(settings):  # Testmodus ignoriert die Sperre
        return False
    d = unlock_date(tag, settings)
    try:
        return bool(d) and date.fromisoformat(d) > today()
    except ValueError:
        return False


templates.env.globals["de_date"] = de_date
templates.env.globals["test_mode"] = test_mode


def greeting_for(c, sound):
    """Begrüßung zum Zettel: gleicher Name (ohne Beachtung der Schreibweise), sonst allgemeine Begrüßung ohne Namen."""
    if not sound or sound["kind"] != "zettel":
        return None
    rows = c.execute("SELECT * FROM sounds WHERE kind='begruessung'").fetchall()
    name = (sound["name"] or "").lower()
    for r in sorted(rows, key=sort_key):
        if name and (r["name"] or "").lower() == name:
            return r
    return next((r for r in sorted(rows, key=sort_key) if not r["name"]), None)


def log_scan(c, request, token, outcome, settings):
    """Protokolliert das Öffnen einer Sticker-Seite (nicht im Testmodus)."""
    if test_mode(settings):
        return
    c.execute("INSERT INTO scans(token,outcome,ua) VALUES(?,?,?)", (token, outcome, (request.headers.get("user-agent") or "")[:200]))


def _minutes(hhmm):
    try:
        h, m = hhmm.split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return None


def in_quiet_hours(settings, now=None):
    a, b = _minutes(settings.get("quiet_from")), _minutes(settings.get("quiet_to"))
    if a is None or b is None or a == b:
        return False
    n = (now or datetime.now()); n = n.hour * 60 + n.minute
    return a <= n < b if a < b else (n >= a or n < b)  # Ruhezeit darf über Mitternacht gehen (22:00–07:00)


def server_muted(settings, now=None):
    """Lautsprecher am PC stumm: per Schalter oder in der eingestellten Ruhezeit."""
    return settings.get("server_mute") == "1" or in_quiet_hours(settings, now)


templates.env.globals["server_muted"] = server_muted
