import csv
import io
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db as database
from . import player
from .assign import MODES, pick_sound
from .db import AUDIO_DIR, db
from .naming import KIND_TITLE, make_label, parse_filename, sort_key

HERE = Path(__file__).parent
app = FastAPI(title="Weihnachtszauber")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


@app.on_event("startup")
def _startup():
    database.init()


# ---------- Hilfsfunktionen ----------
def render(request, name, **ctx):
    with db() as c:
        ctx["settings"] = database.get_settings(c)
    ctx["modes"] = MODES
    return templates.TemplateResponse(request, name, ctx)


def base_url(request, settings):
    b = (settings.get("base_url") or "").strip().rstrip("/")
    return b or str(request.base_url).rstrip("/")


def tag_url(request, settings, token):
    return f"{base_url(request, settings)}/t/{token}"


def sounds_sorted(c):
    return sorted(c.execute("SELECT * FROM sounds").fetchall(), key=sort_key)


def new_token(c):
    while True:
        t = secrets.token_urlsafe(6).replace("_", "x").replace("-", "y")
        if not c.execute("SELECT 1 FROM tags WHERE token=?", (t,)).fetchone():
            return t


def import_audio(c, filename, data: bytes):
    filename = Path(filename).name
    if not filename.lower().endswith((".mp3", ".wav", ".ogg", ".m4a")):
        return None
    safe = re.sub(r"[^\w.\-äöüÄÖÜß]", "_", filename)
    (AUDIO_DIR / safe).write_bytes(data)
    kind, name, num = parse_filename(filename)
    label = make_label(kind, name, num, filename)
    c.execute(
        "INSERT INTO sounds(filename,kind,name,number,label) VALUES(?,?,?,?,?) "
        "ON CONFLICT(filename) DO UPDATE SET kind=excluded.kind,name=excluded.name,number=excluded.number,label=excluded.label",
        (safe, kind, name, num, label))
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


def output_for(request, settings):
    dev = request.cookies.get("wz_ausgabe")
    return dev if dev in ("handy", "server") else settings["output"]


# ---------- Seiten ----------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    with db() as c:
        n = {"sounds": c.execute("SELECT COUNT(*) FROM sounds").fetchone()[0],
             "tags": c.execute("SELECT COUNT(*) FROM tags").fetchone()[0],
             "offen": c.execute("SELECT COUNT(*) FROM tags WHERE sound_id IS NULL").fetchone()[0]}
    return render(request, "home.html", n=n)


@app.get("/neu", response_class=HTMLResponse)
def neu(request: Request):
    with db() as c:
        sounds = sounds_sorted(c)
        names = sorted({s["name"] for s in sounds if s["name"]})
        used = {r[0] for r in c.execute("SELECT sound_id FROM tags WHERE sound_id IS NOT NULL")}
    return render(request, "neu.html", sounds=sounds, names=names, used=used)


@app.get("/sounds", response_class=HTMLResponse)
def sounds_page(request: Request, msg: str = ""):
    with db() as c:
        rows = c.execute("""SELECT s.*, (SELECT COUNT(*) FROM tags t WHERE t.sound_id=s.id) AS used FROM sounds s""").fetchall()
    return render(request, "sounds.html", sounds=sorted(rows, key=sort_key), msg=msg)


@app.post("/sounds/import")
async def sounds_import(files: list[UploadFile] = File(...)):
    n = 0
    with db() as c:
        for f in files:
            if f.filename and import_audio(c, f.filename, await f.read()):
                n += 1
    return RedirectResponse(f"/sounds?msg={n}+Dateien+importiert", status_code=303)


@app.post("/sounds/import-ordner")
def sounds_import_dir(path: str = Form(...)):
    d = Path(path).expanduser()
    if not d.is_dir():
        raise HTTPException(400, "Ordner nicht gefunden")
    n = 0
    with db() as c:
        for f in sorted(d.iterdir()):
            if f.is_file() and import_audio(c, f.name, f.read_bytes()):
                n += 1
    return RedirectResponse(f"/sounds?msg={n}+Dateien+importiert", status_code=303)


@app.post("/sounds/{sid}/loeschen")
def sound_delete(sid: int):
    with db() as c:
        r = c.execute("SELECT filename FROM sounds WHERE id=?", (sid,)).fetchone()
        if r:
            (AUDIO_DIR / r["filename"]).unlink(missing_ok=True)
            c.execute("DELETE FROM sounds WHERE id=?", (sid,))
    return RedirectResponse("/sounds", status_code=303)


@app.get("/audio/{sid}")
def audio(sid: int):
    with db() as c:
        r = c.execute("SELECT filename FROM sounds WHERE id=?", (sid,)).fetchone()
    if not r or not (AUDIO_DIR / r["filename"]).exists():
        raise HTTPException(404)
    return FileResponse(AUDIO_DIR / r["filename"])


@app.get("/tags", response_class=HTMLResponse)
def tags_page(request: Request):
    with db() as c:
        s = database.get_settings(c)
        tags = tag_rows(c)
        sounds = sounds_sorted(c)
    urls = {t["token"]: tag_url(request, s, t["token"]) for t in tags}
    return render(request, "tags.html", tags=tags, sounds=sounds, urls=urls)


@app.get("/statistik", response_class=HTMLResponse)
def stats(request: Request):
    with db() as c:
        tags = tag_rows(c)
        top = c.execute("""SELECT s.label, COUNT(*) n FROM plays p JOIN sounds s ON s.id=p.sound_id
                           GROUP BY s.id ORDER BY n DESC LIMIT 10""").fetchall()
        total = c.execute("SELECT COUNT(*) FROM plays").fetchone()[0]
        unused = c.execute("""SELECT label FROM sounds WHERE id NOT IN (SELECT sound_id FROM tags WHERE sound_id IS NOT NULL)""").fetchall()
    counts = {}
    for t in tags:
        counts[status(t)] = counts.get(status(t), 0) + 1
    return render(request, "stats.html", counts=counts, top=top, total=total, unused=unused, ntags=len(tags))


@app.get("/einstellungen", response_class=HTMLResponse)
def settings_page(request: Request, ok: str = ""):
    return render(request, "settings.html", ok=ok, device=request.cookies.get("wz_ausgabe", ""))


@app.post("/einstellungen")
def settings_save(base_url: str = Form(""), output: str = Form("handy"), player_cmd: str = Form("auto"),
                  mode: str = Form("verteilt"), device: str = Form("")):
    with db() as c:
        database.set_setting(c, "base_url", base_url.strip().rstrip("/"))
        database.set_setting(c, "output", output if output in ("handy", "server") else "handy")
        database.set_setting(c, "player", player_cmd.strip() or "auto")
        database.set_setting(c, "mode", mode if mode in MODES else "verteilt")
    r = RedirectResponse("/einstellungen?ok=1", status_code=303)
    if device in ("handy", "server"):
        r.set_cookie("wz_ausgabe", device, max_age=3600 * 24 * 365)
    else:
        r.delete_cookie("wz_ausgabe")
    return r


# ---------- Abspielseite ----------
@app.get("/t/{token}", response_class=HTMLResponse)
def play_page(request: Request, token: str, admin: str = ""):
    with db() as c:
        t = c.execute("SELECT t.*, s.label, s.filename FROM tags t LEFT JOIN sounds s ON s.id=t.sound_id WHERE token=?", (token,)).fetchone()
        s = database.get_settings(c)
        if not t:
            return render(request, "play.html", tag=None, token=token, out="handy", admin=False, sounds=[])
        out = output_for(request, s)
        sounds = sounds_sorted(c) if (admin or not t["sound_id"]) else []
        if t["sound_id"] and out == "server" and not admin:
            if player.play(AUDIO_DIR / t["filename"], s["player"]):
                c.execute("INSERT INTO plays(token,sound_id,via) VALUES(?,?,?)", (token, t["sound_id"], "server"))
            else:
                out = "handy"
    return render(request, "play.html", tag=t, token=token, out=out, admin=bool(admin), sounds=sounds)


@app.post("/t/{token}/gespielt")
def played(token: str, via: str = Form("handy")):
    with db() as c:
        t = c.execute("SELECT sound_id FROM tags WHERE token=?", (token,)).fetchone()
        if not t:
            raise HTTPException(404)
        c.execute("INSERT INTO plays(token,sound_id,via) VALUES(?,?,?)", (token, t["sound_id"], via))
    return {"ok": True}


@app.post("/t/{token}/server-abspielen")
def server_play(token: str):
    with db() as c:
        t = c.execute("SELECT t.sound_id, s.filename FROM tags t JOIN sounds s ON s.id=t.sound_id WHERE token=?", (token,)).fetchone()
        if not t:
            raise HTTPException(404)
        ok = player.play(AUDIO_DIR / t["filename"], database.get_settings(c)["player"])
        if ok:
            c.execute("INSERT INTO plays(token,sound_id,via) VALUES(?,?,?)", (token, t["sound_id"], "server"))
    return {"ok": ok, "fehler": None if ok else "Kein Abspielprogramm (mpv/ffplay) gefunden"}


@app.post("/sounds/{sid}/testen")
def test_sound(sid: int):
    """Testabspielen auf dem Server, ohne Statistik."""
    with db() as c:
        r = c.execute("SELECT filename FROM sounds WHERE id=?", (sid,)).fetchone()
        s = database.get_settings(c)
    if not r:
        raise HTTPException(404)
    return {"ok": player.play(AUDIO_DIR / r["filename"], s["player"])}


# ---------- API: Sticker anlegen / schreiben / zuordnen ----------
@app.post("/api/tags")
async def api_create_tag(request: Request):
    """Legt einen Sticker an. JSON: {sound_id | auto: {mode,name,kind}, note}."""
    body = await request.json()
    with db() as c:
        s = database.get_settings(c)
        sid = body.get("sound_id")
        if not sid and body.get("auto") is not None:
            a = body["auto"]
            picked = pick_sound(c, a.get("mode") or s["mode"], a.get("name") or None, a.get("kind") or None)
            if not picked:
                return JSONResponse({"fehler": "Kein passender Sound mehr frei (Pool leer oder aufgebraucht)."}, status_code=409)
            sid = picked["id"]
        token = new_token(c)
        c.execute("INSERT INTO tags(token,sound_id,note) VALUES(?,?,?)", (token, sid, body.get("note", "")))
        label = c.execute("SELECT label FROM sounds WHERE id=?", (sid,)).fetchone() if sid else None
    return {"token": token, "url": tag_url(request, s, token), "label": label["label"] if label else None}


@app.post("/api/tags/{token}/geschrieben")
async def api_written(token: str, request: Request):
    body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
    with db() as c:
        c.execute("UPDATE tags SET written_at=CURRENT_TIMESTAMP, locked=? WHERE token=?", (1 if body.get("gesperrt") else 0, token))
    return {"ok": True}


@app.post("/api/tags/{token}/loeschen")
def api_delete(token: str):
    with db() as c:
        c.execute("DELETE FROM plays WHERE token=?", (token,))
        c.execute("DELETE FROM tags WHERE token=?", (token,))
    return {"ok": True}


@app.post("/tags/{token}/zuordnen")
def assign(token: str, sound_id: str = Form(""), note: str = Form(""), next: str = Form("/tags")):
    with db() as c:
        c.execute("UPDATE tags SET sound_id=?, note=? WHERE token=?", (int(sound_id) if sound_id else None, note, token))
    return RedirectResponse(next if next.startswith("/") else "/tags", status_code=303)


@app.post("/tags/{token}/reset")
def reset_plays(token: str):
    with db() as c:
        c.execute("DELETE FROM plays WHERE token=?", (token,))
    return RedirectResponse("/tags", status_code=303)


@app.post("/tags/auto-zuordnen")
def auto_assign(mode: str = Form("verteilt"), name: str = Form(""), kind: str = Form("")):
    """Alle Sticker ohne Sound automatisch belegen."""
    n = 0
    with db() as c:
        for t in c.execute("SELECT token FROM tags WHERE sound_id IS NULL ORDER BY created, rowid").fetchall():
            p = pick_sound(c, mode, name or None, kind or None)
            if not p:
                break
            c.execute("UPDATE tags SET sound_id=? WHERE token=?", (p["id"], t["token"]))
            n += 1
    return RedirectResponse(f"/tags?msg={n}", status_code=303)


@app.get("/export.csv")
def export_csv(request: Request):
    with db() as c:
        s = database.get_settings(c)
        tags = tag_rows(c)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["token", "url", "sound", "notiz", "status"])
    for t in tags:
        w.writerow([t["token"], tag_url(request, s, t["token"]), t["sound_label"] or "", t["note"], status(t)])
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=weihnachtszauber-sticker.csv"})
