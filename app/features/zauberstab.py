"""Zauberstab: Schnittstelle für die Bluetooth-Brücke (zauberstab/bruecke).

Der Stab liest den Sticker und meldet den Inhalt (die URL oder nur den Token) per BLE an den Laptop.
Die Brücke schickt ihn hierher; der Server spielt den Zettel auf dem PC-Lautsprecher bzw. dem
Bluetooth-Lautsprecher (wie beim Antippen mit dem Handy, inkl. Begrüßung, Sperre, Stumm, Statistik).
Die Antwort enthält ein Ergebnis (`status`), das die Brücke als Rückmeldung an den Stab zurückgibt (LED/Vibration).
Im öffentlichen Modus gibt es diese Schnittstelle nicht (404 durch die Sperre in security.py).
"""
import json
import re
import time

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

from .. import db as database
from .. import player
from ..common import greeting_for, is_locked, log_scan, register_tool, render, server_muted, test_mode
from ..db import AUDIO_DIR, db

router = APIRouter()
register_tool("/zauberstab", "🪄", "Zauberstab", "Verbindung, Akkustand und zuletzt gelesene Sticker des Zauberstabs")
TOKEN_RE = re.compile(r"/t/([A-Za-z0-9]{1,64})(?:[/?#]|$)")


def extract_token(payload):
    """Token aus einer URL (…/t/<token>) oder einem nackten Token."""
    p = (payload or "").strip()
    m = TOKEN_RE.search(p)
    if m:
        return m.group(1)
    return p if re.fullmatch(r"[A-Za-z0-9]{1,64}", p) else None


async def _scan(request: Request):
    try:
        data = await request.json()
    except ValueError:
        data = {}
    raw = str(data.get("payload", "")).strip() if isinstance(data, dict) else ""
    if raw.upper().startswith("UID:"):  # Tag ohne Weihnachtszauber-URL: nur die UID ist bekannt
        return {"ok": False, "status": "uid", "text": f"Tag ohne Weihnachtszauber-URL (UID {raw[4:]}): bitte im Server auf den Sticker schreiben"}
    token = extract_token(str(data.get("payload", "")) if isinstance(data, dict) else "")
    if not token:
        return JSONResponse({"ok": False, "status": "ungueltig", "text": "Kein Weihnachtszauber-Sticker"}, status_code=400)
    with db() as c:
        st = database.get_settings(c)
        t = c.execute("SELECT t.*, s.filename, s.kind AS sound_kind, s.name AS sound_name FROM tags t "
                      "LEFT JOIN sounds s ON s.id=t.sound_id WHERE token=?", (token,)).fetchone()
        if not t:
            log_scan(c, request, token, "unbekannt", st)
            return {"ok": False, "status": "unbekannt", "text": "Sticker unbekannt"}
        if not t["sound_id"]:
            log_scan(c, request, token, "leer", st)
            return {"ok": False, "status": "leer", "text": "Sticker hat noch keinen Zettel"}
        if is_locked(t, st):
            log_scan(c, request, token, "gesperrt", st)
            return {"ok": False, "status": "gesperrt", "text": "Noch gesperrt"}
        if server_muted(st):
            log_scan(c, request, token, "ok", st)
            return {"ok": False, "status": "stumm", "text": "Lautsprecher am PC ist stumm"}
        files = [t["filename"]]
        if st["greet_first"] == "1" and not c.execute("SELECT 1 FROM plays WHERE token=?", (token,)).fetchone():
            g = greeting_for(c, {"kind": t["sound_kind"], "name": t["sound_name"]})
            if g:
                files.insert(0, g["filename"])
        if not player.play([AUDIO_DIR / f for f in files], st["player"]):
            return {"ok": False, "status": "fehler", "text": "Kein Abspielprogramm (mpv/ffplay) gefunden"}
        log_scan(c, request, token, "ok", st)
        if not test_mode(st):
            c.execute("INSERT INTO plays(token,sound_id,via) VALUES(?,?,?)", (token, t["sound_id"], "server"))
    return {"ok": True, "status": "ok", "text": "Spielt"}


# ---- Status des Stabs (von der Brücke gemeldet) und Protokoll der gelesenen Sticker ----
STATE = {"verbunden": False, "akku_mv": None, "gemeldet": 0.0, "scan_ts": 0.0}
STALE_S = 75  # so lange gilt eine Meldung der Brücke; danach „Brücke antwortet nicht"
LOG_KEEP = 300

# Ruhespannung einer LiPo-Zelle -> Ladestand in % (grobe Kennlinie)
_CURVE = [(3.30, 0), (3.50, 5), (3.60, 15), (3.70, 30), (3.80, 50), (3.90, 65), (4.00, 80), (4.10, 92), (4.20, 100)]


def akku_prozent(mv):
    if mv is None:
        return None
    v = mv / 1000
    if v <= _CURVE[0][0]:
        return 0
    for (v0, p0), (v1, p1) in zip(_CURVE, _CURVE[1:]):
        if v <= v1:
            return round(p0 + (p1 - p0) * (v - v0) / (v1 - v0))
    return 100


def status_info():
    """Zustand für die Anzeige: bruecke (läuft/meldet sich), verbunden, akku_mv, akku_prozent, scan_vor_s."""
    now = time.time()
    fresh = STATE["gemeldet"] and now - STATE["gemeldet"] < STALE_S
    return {"bruecke": bool(fresh), "verbunden": bool(fresh and STATE["verbunden"]), "akku_mv": STATE["akku_mv"] if fresh else None,
            "akku_prozent": akku_prozent(STATE["akku_mv"]) if fresh else None,
            "gemeldet_vor_s": int(now - STATE["gemeldet"]) if STATE["gemeldet"] else None}


@router.post("/api/zauberstab/scan")
async def scan(request: Request):
    res = await _scan(request)
    try:
        data = await request.json()
    except ValueError:
        data = {}
    raw = str(data.get("payload", "")).strip()[:60] if isinstance(data, dict) else ""
    body = res if isinstance(res, dict) else json.loads(res.body)
    STATE["scan_ts"] = time.time()
    with db() as c:
        c.execute("INSERT INTO wand_log(payload,status,text) VALUES(?,?,?)", (raw, body.get("status", ""), body.get("text", "")))
        c.execute("DELETE FROM wand_log WHERE id <= (SELECT MAX(id) FROM wand_log) - ?", (LOG_KEEP,))
    return res


@router.post("/api/zauberstab/status")
async def set_status(request: Request):
    try:
        data = await request.json()
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    mv = data.get("akku_mv")
    STATE["verbunden"] = bool(data.get("verbunden"))
    STATE["akku_mv"] = int(mv) if isinstance(mv, (int, float)) and 2500 <= mv <= 4500 else None
    STATE["gemeldet"] = time.time()
    return {"ok": True}


@router.get("/api/zauberstab/status")
def get_status():
    return status_info()


@router.get("/zauberstab", response_class=HTMLResponse)
def page(request: Request):
    with db() as c:
        rows = c.execute("SELECT datetime(ts,'localtime') AS ts, payload, status, text FROM wand_log ORDER BY id DESC LIMIT 50").fetchall()
    return render(request, "zauberstab.html", info=status_info(), rows=rows)
