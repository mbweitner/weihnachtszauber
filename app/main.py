import csv
import io
import re
import secrets
import socket
import os
from pathlib import Path

import segno
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import db as database
from . import player
from . import security
from .security import PUBLIC
from .pdf import NameStyle, list_fonts, make_pdf, make_preview
from .db import AUDIO_DIR, db
from .common import (base_url, greeting_for, server_muted, log_scan, is_locked, test_mode, today, unlock_date, import_audio, new_token, output_for, register_tool, render, sounds_sorted, status, tag_rows,
                     tag_url, templates)
from .naming import KIND_TITLE, sort_key

HERE = Path(__file__).parent
app = FastAPI(title="Weihnachtszauber")
def _include_features():
    import importlib
    import pkgutil
    from . import features
    for m in pkgutil.iter_modules(features.__path__):
        mod = importlib.import_module(f"{features.__name__}.{m.name}")
        if hasattr(mod, "router"):
            app.include_router(mod.router)


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


def lan_address():
    """Adresse, unter der der Server im Heimnetz erreichbar ist (IP des PCs + Port + http/https)."""
    ip = "localhost"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("10.255.255.255", 1))  # sendet nichts, ermittelt nur die Netzwerkkarte
            ip = sk.getsockname()[0]
    except OSError:
        pass
    scheme = os.environ.get("WZ_SCHEME", "http")
    port = os.environ.get("WZ_PORT", "8000")
    return f"{scheme}://{ip}:{port}"


def qr_svg(text):
    return segno.make(text, error="m").svg_inline(scale=6, border=2, dark="#1f5a3f", light="#ffffff", omitsize=False)


@app.on_event("startup")
def _startup():
    database.init()
    if PUBLIC:
        print("\n🌍 Weihnachtszauber läuft im ÖFFENTLICHEN Modus (nur Abspielseiten, nur über den Tunnel erreichbar).\n")
        return
    addr = lan_address()
    print("\n🎄 Weihnachtszauber läuft. Adresse für das Handy:\n\n    " + addr + "\n")
    try:
        segno.make(addr, error="l").terminal(compact=True)
    except Exception:
        pass
    print("\n(Diese Adresse steht auch unter " + addr + "/verbinden)\n")


# ---------- Seiten ----------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    with db() as c:
        n = {"sounds": c.execute("SELECT COUNT(*) FROM sounds").fetchone()[0],
             "tags": c.execute("SELECT COUNT(*) FROM tags").fetchone()[0],
             "offen": c.execute("SELECT COUNT(*) FROM tags WHERE sound_id IS NULL").fetchone()[0]}
        from .features.pruefen import problems
        warn = problems(c)["count"]
    return render(request, "home.html", n=n, warn=warn)


@app.get("/neu")
def neu():
    return RedirectResponse("/schreiben", status_code=303)


@app.get("/schreiben", response_class=HTMLResponse)
def schreiben(request: Request):
    return render(request, "schreiben.html")


@app.get("/api/sounds")
def api_sounds():
    with db() as c:
        rows = c.execute("""SELECT s.id,s.label,s.kind,s.name,s.number,s.filename,
            (SELECT COUNT(*) FROM tags t WHERE t.sound_id=s.id) AS used FROM sounds s""").fetchall()
    return [dict(r) for r in sorted(rows, key=sort_key)]


@app.get("/sounds", response_class=HTMLResponse)
def sounds_page(request: Request, msg: str = ""):
    with db() as c:
        rows = c.execute("""SELECT s.*, (SELECT COUNT(*) FROM tags t WHERE t.sound_id=s.id) AS used FROM sounds s""").fetchall()
    rows = sorted(rows, key=sort_key)
    names = sorted({r["name"] for r in rows if r["name"]})
    return render(request, "sounds.html", sounds=rows, names=names, msg=msg)


@app.post("/sounds/import")
async def sounds_import(files: list[UploadFile] = File(...), normalize: str = Form("")):
    n = 0
    from .features.lautstaerke import ffmpeg_ok
    with db() as c:
        for f in files:
            if f.filename and import_audio(c, f.filename, await f.read(), normalize=bool(normalize) and ffmpeg_ok()):
                n += 1
    warn = "" if not normalize or ffmpeg_ok() else ".+Lautstärke+NICHT+angeglichen:+ffmpeg+fehlt+(sudo+apt+install+ffmpeg)"
    return RedirectResponse(f"/sounds?msg={n}+Dateien+importiert{warn}", status_code=303)


@app.post("/sounds/import-ordner")
def sounds_import_dir(path: str = Form(...), normalize: str = Form("")):
    d = Path(path).expanduser()
    if not d.is_dir():
        raise HTTPException(400, "Ordner nicht gefunden")
    n = 0
    from .features.lautstaerke import ffmpeg_ok
    with db() as c:
        for f in sorted(d.iterdir()):
            if f.is_file() and import_audio(c, f.name, f.read_bytes(), normalize=bool(normalize) and ffmpeg_ok()):
                n += 1
    warn = "" if not normalize or ffmpeg_ok() else ".+Lautstärke+NICHT+angeglichen:+ffmpeg+fehlt+(sudo+apt+install+ffmpeg)"
    return RedirectResponse(f"/sounds?msg={n}+Dateien+importiert{warn}", status_code=303)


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


@app.get("/t/{token}/a/{sid}")
def token_audio(token: str, sid: int):
    """Audiodatei zu einem Sticker: nur der Sound des Stickers (und dessen Begrüßung), nicht frei durchzählbar."""
    with db() as c:
        t = c.execute("SELECT t.sound_id, t.unlock_date, s.kind, s.name FROM tags t LEFT JOIN sounds s ON s.id=t.sound_id WHERE t.token=?", (token,)).fetchone()
        if not t or not t["sound_id"]:
            raise HTTPException(404)
        if is_locked(t, database.get_settings(c)):
            raise HTTPException(403, "Noch gesperrt")
        ok = {t["sound_id"]}
        g = greeting_for(c, {"kind": t["kind"], "name": t["name"]})
        if g:
            ok.add(g["id"])
        r = c.execute("SELECT filename FROM sounds WHERE id=?", (sid,)).fetchone() if sid in ok else None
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
    from collections import Counter
    dups = {k for k, v in Counter(t["sound_id"] for t in tags if t["sound_id"]).items() if v > 1}
    return render(request, "tags.html", tags=tags, sounds=sounds, urls=urls, dups=dups)


@app.get("/statistik", response_class=HTMLResponse)
def stats(request: Request):
    with db() as c:
        tags = tag_rows(c)
        sounds = c.execute("""SELECT s.*, (SELECT COUNT(*) FROM tags t WHERE t.sound_id=s.id) AS used FROM sounds s""").fetchall()
        total = c.execute("SELECT COUNT(*) FROM plays").fetchone()[0]
    counts = {}
    for t in tags:
        counts[status(t)] = counts.get(status(t), 0) + 1
    names = {}
    for sd in sounds:
        n = names.setdefault(sd["name"] or "(ohne Name)", {"sounds": 0, "belegt": 0, "tags": 0, "doppelt": 0})
        n["sounds"] += 1
        n["tags"] += sd["used"]
        n["belegt"] += 1 if sd["used"] else 0
        n["doppelt"] += 1 if sd["used"] > 1 else 0
    nums = {}
    for sd in sounds:
        if sd["kind"] == "zettel" and sd["number"] is not None:
            nums[sd["number"]] = nums.get(sd["number"], 0) + sd["used"]
    max_sound = max([sd["used"] for sd in sounds] or [0])
    return render(request, "stats.html", counts=counts, total=total, ntags=len(tags), names=dict(sorted(names.items())),
                  sounds=sorted(sounds, key=sort_key), nums=dict(sorted(nums.items())), max_sound=max_sound,
                  ohne_sound=sum(1 for t in tags if not t["sound_id"]))


@app.get("/einstellungen", response_class=HTMLResponse)
def settings_page(request: Request, ok: str = ""):
    return render(request, "settings.html", ok=ok, device=request.cookies.get("wz_ausgabe", ""))


@app.post("/einstellungen")
def settings_save(base_url: str = Form(""), output: str = Form("handy"), player_cmd: str = Form("auto"),
                  device: str = Form(""), unlock_global: str = Form(""), greet_first: str = Form(""),
                  quiet_from: str = Form(""), quiet_to: str = Form("")):
    with db() as c:
        database.set_setting(c, "base_url", base_url.strip().rstrip("/"))
        database.set_setting(c, "output", output if output in ("handy", "server") else "handy")
        database.set_setting(c, "player", player_cmd.strip() or "auto")
        database.set_setting(c, "unlock_global", unlock_global.strip())
        database.set_setting(c, "greet_first", "1" if greet_first else "")
        database.set_setting(c, "quiet_from", quiet_from.strip())
        database.set_setting(c, "quiet_to", quiet_to.strip())
    r = RedirectResponse("/einstellungen?ok=1", status_code=303)
    if device in ("handy", "server"):
        r.set_cookie("wz_ausgabe", device, max_age=3600 * 24 * 365)
    else:
        r.delete_cookie("wz_ausgabe")
    return r


# ---------- Abspielseite ----------
@app.get("/t/{token}", response_class=HTMLResponse)
def play_page(request: Request, token: str, admin: str = ""):
    if PUBLIC:
        admin = ""  # öffentlich nie Verwaltungsansicht
    with db() as c:
        t = c.execute("SELECT t.*, s.label, s.filename, s.kind AS sound_kind, s.name AS sound_name FROM tags t LEFT JOIN sounds s ON s.id=t.sound_id WHERE token=?", (token,)).fetchone()
        s = database.get_settings(c)
        if not t:
            if not admin:
                log_scan(c, request, token, "unbekannt", s)
            return render(request, "play.html", tag=None, token=token, out="handy", admin=False, sounds=[],
                          status_code=404 if PUBLIC else 200)
        out = "handy" if PUBLIC else output_for(request, s)  # öffentlich nie auf dem PC-Lautsprecher abspielen
        sounds = sounds_sorted(c) if (not PUBLIC and admin or not t["sound_id"]) else []
        if t["sound_id"] and not admin and is_locked(t, s):  # Abspiel-Sperre
            d = unlock_date(t, s)
            log_scan(c, request, token, "gesperrt", s)
            from datetime import date as _d
            return render(request, "play.html", tag=t, token=token, out=out, admin=False, sounds=[], locked=d,
                          days_left=(_d.fromisoformat(d) - today()).days)
        if not admin:
            log_scan(c, request, token, "ok" if t["sound_id"] else "leer", s)
        # Begrüßung vor dem Zettel beim ersten Abspielen
        queue = [t["sound_id"]] if t["sound_id"] else []
        files = [t["filename"]] if t["sound_id"] else []
        if t["sound_id"] and not admin and s["greet_first"] == "1" and not c.execute("SELECT 1 FROM plays WHERE token=?", (token,)).fetchone():
            g = greeting_for(c, {"kind": t["sound_kind"], "name": t["sound_name"]})
            if g:
                queue.insert(0, g["id"]); files.insert(0, g["filename"])
        muted = False
        if out == "server" and server_muted(s) and not admin:  # Stumm-Schalter / Ruhezeit
            out, muted = "handy", True
        if t["sound_id"] and out == "server" and not admin:
            if player.play([AUDIO_DIR / f for f in files], s["player"]):
                if not test_mode(s):
                    c.execute("INSERT INTO plays(token,sound_id,via) VALUES(?,?,?)", (token, t["sound_id"], "server"))
            else:
                out = "handy"
    return render(request, "play.html", tag=t, token=token, out=out, admin=bool(admin), sounds=sounds, queue=queue, muted=muted)


@app.post("/t/{token}/gespielt")
def played(token: str, via: str = Form("handy")):
    via = via if via in ("handy", "server") and not PUBLIC else "handy"
    with db() as c:
        t = c.execute("SELECT sound_id, unlock_date FROM tags WHERE token=?", (token,)).fetchone()
        if not t:
            raise HTTPException(404)
        st = database.get_settings(c)
        if is_locked(t, st):
            raise HTTPException(403, "Noch gesperrt")
        if not test_mode(st):  # Testmodus: nicht zählen
            c.execute("INSERT INTO plays(token,sound_id,via) VALUES(?,?,?)", (token, t["sound_id"], via))
    return {"ok": True}


@app.post("/t/{token}/server-abspielen")
def server_play(token: str):
    if PUBLIC:
        raise HTTPException(404)
    with db() as c:
        t = c.execute("SELECT t.sound_id, t.unlock_date, s.filename FROM tags t JOIN sounds s ON s.id=t.sound_id WHERE token=?", (token,)).fetchone()
        if not t:
            raise HTTPException(404)
        if is_locked(t, database.get_settings(c)):
            raise HTTPException(403, "Noch gesperrt")
        st = database.get_settings(c)
        if server_muted(st):
            return {"ok": False, "fehler": "Der Lautsprecher am PC ist stumm."}
        ok = player.play(AUDIO_DIR / t["filename"], st["player"])
        if ok and not test_mode(st):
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
def _check_free(c, sid, allow, token=None):
    """409, wenn der Sound schon (an einen anderen Sticker) vergeben ist und Mehrfachvergabe nicht freigegeben wurde."""
    if not sid or allow:
        return None
    r = c.execute("SELECT COUNT(*) n FROM tags WHERE sound_id=? AND token IS NOT ?", (sid, token)).fetchone()
    if r["n"]:
        l = c.execute("SELECT label FROM sounds WHERE id=?", (sid,)).fetchone()
        return JSONResponse({"fehler": f"„{l['label']}“ ist schon {r['n']}× vergeben.", "doppelt": True}, status_code=409)
    return None


@app.post("/api/tags")
async def api_create_tag(request: Request):
    """Legt einen Sticker an. JSON: {sound_id, note, allow_duplicate}."""
    body = await request.json()
    with db() as c:
        s = database.get_settings(c)
        sid = body.get("sound_id")
        if sid and not c.execute("SELECT 1 FROM sounds WHERE id=?", (sid,)).fetchone():
            return JSONResponse({"fehler": "Sound nicht gefunden"}, status_code=404)
        err = _check_free(c, sid, body.get("allow_duplicate"))
        if err:
            return err
        token = new_token(c)
        recipient = (body.get("recipient") or "").strip()
        if not recipient and sid:  # Standard: Name aus dem Sound (z. B. "Lian")
            recipient = c.execute("SELECT name FROM sounds WHERE id=?", (sid,)).fetchone()["name"] or ""
        c.execute("INSERT INTO tags(token,sound_id,note,gift,recipient,no) VALUES(?,?,?,?,?,(SELECT COALESCE(MAX(no),0)+1 FROM tags))",
                  (token, sid, body.get("note", ""), (body.get("gift") or "").strip(), recipient))
        label = c.execute("SELECT label FROM sounds WHERE id=?", (sid,)).fetchone() if sid else None
    return {"token": token, "url": tag_url(request, s, token), "label": label["label"] if label else None}


@app.post("/api/tags/{token}/sound")
async def api_assign(token: str, request: Request):
    """Ordnet einem bestehenden Sticker einen Sound zu. JSON: {sound_id|null, note?, allow_duplicate}."""
    body = await request.json()
    with db() as c:
        t = c.execute("SELECT note FROM tags WHERE token=?", (token,)).fetchone()
        if not t:
            return JSONResponse({"fehler": "Unbekannter Sticker"}, status_code=404)
        sid = body.get("sound_id")
        err = _check_free(c, sid, body.get("allow_duplicate"), token)
        if err:
            return err
        c.execute("UPDATE tags SET sound_id=?, note=?, gift=COALESCE(?,gift), recipient=COALESCE(?,recipient) WHERE token=?",
                  (sid, body.get("note", t["note"]), body.get("gift"), body.get("recipient"), token))
        if "unlock_date" in body:
            ud = (body["unlock_date"] or "").strip() or None
            try:
                if ud:
                    __import__("datetime").date.fromisoformat(ud)
            except ValueError:
                return JSONResponse({"fehler": "Ungültiges Datum"}, status_code=400)
            c.execute("UPDATE tags SET unlock_date=? WHERE token=?", (ud, token))
        l = c.execute("SELECT label FROM sounds WHERE id=?", (sid,)).fetchone() if sid else None
    return {"ok": True, "label": l["label"] if l else None}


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
def assign(token: str, sound_id: str = Form(""), note: str = Form(""), next: str = Form("/tags"), allow_duplicate: str = Form(""),
           gift: str = Form(None), recipient: str = Form(None)):
    with db() as c:
        sid = int(sound_id) if sound_id else None
        if _check_free(c, sid, allow_duplicate, token):
            return RedirectResponse(f"{next}{'&' if '?' in next else '?'}doppelt=1", status_code=303)
        c.execute("UPDATE tags SET sound_id=?, note=?, gift=COALESCE(?,gift), recipient=COALESCE(?,recipient) WHERE token=?",
                  (sid, note, gift, recipient, token))
    return RedirectResponse(next if next.startswith("/") else "/tags", status_code=303)


@app.post("/tags/{token}/reset")
def reset_plays(token: str):
    with db() as c:
        c.execute("DELETE FROM plays WHERE token=?", (token,))
    return RedirectResponse("/tags", status_code=303)


@app.get("/export.csv")
def export_csv(request: Request):
    with db() as c:
        s = database.get_settings(c)
        tags = tag_rows(c)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["nr", "token", "url", "sound", "für wen", "geschenk", "notiz", "status"])
    for t in tags:
        w.writerow([t["no"], t["token"], tag_url(request, s, t["token"]), t["sound_label"] or "", t["recipient"], t["gift"], t["note"], status(t)])
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=weihnachtszauber-sticker.csv"})


@app.get("/ca.crt")
def ca_cert():
    """Root-CA von mkcert zum Installieren auf Handys (siehe scripts/zertifikat.sh)."""
    f = Path("certs/rootCA.pem")
    if not f.exists():
        raise HTTPException(404, "Noch kein Zertifikat erzeugt (scripts/zertifikat.sh)")
    return FileResponse(f, media_type="application/x-x509-ca-cert", filename="weihnachtszauber-ca.crt")


@app.get("/verbinden", response_class=HTMLResponse)
def verbinden(request: Request):
    addr = lan_address()
    with db() as c:
        configured = database.get_settings(c)["base_url"]
    cert = Path("certs/rootCA.pem").exists()
    return render(request, "verbinden.html", addr=addr, addr_qr=qr_svg(addr), ca_url=f"{addr}/ca.crt",
                  ca_qr=qr_svg(f"{addr}/ca.crt") if cert and addr.startswith("https") else None, configured=configured, current=str(request.base_url).rstrip("/"))


@app.get("/api/player")
def player_status():
    return {"status": player.status()}


@app.post("/api/player/pause")
def player_pause():
    return {"status": player.pause()}


@app.post("/api/player/stop")
def player_stop():
    player.stop()
    return {"status": "stopped"}


@app.get("/api/tags/{token}")
def api_tag_info(token: str):
    """Infos zu einem Sticker (für die Auslese-Ansicht)."""
    with db() as c:
        t = next((r for r in tag_rows(c) if r["token"] == token), None)
    if not t:
        return JSONResponse({"bekannt": False}, status_code=404)
    return {"bekannt": True, "token": token, "sound": t["sound_label"], "note": t["note"], "no": t["no"], "gift": t["gift"], "recipient": t["recipient"], "unlock_date": t["unlock_date"], "status": status(t),
            "plays": t["plays"], "last_played": t["last_played"], "created": t["created"], "written_at": t["written_at"],
            "locked": bool(t["locked"])}


def _f(form, key, default, cast=str):
    try:
        v = form.get(key)
        return cast(v) if v not in (None, "") else default
    except (TypeError, ValueError):
        return default


def parse_style(form):
    one = lambda k, allowed, d: form.get(k) if form.get(k) in allowed else d
    return NameStyle(
        font=form.get("font") or "Helvetica-Bold",
        size_mode=one("size_mode", ("auto", "fixed"), "auto"), size=max(4, min(120, _f(form, "size", 14, float))),
        color=form.get("color") or "#1a261f", bg=one("bg", ("none", "light", "dark", "custom"), "light"),
        bg_color=form.get("bg_color") or "#ffffff", bg_opacity=max(0, min(1, _f(form, "bg_opacity", .82, float))),
        vpos=one("vpos", ("top", "middle", "bottom", "below"), "bottom"), hpos=one("hpos", ("left", "center", "right"), "center"),
        rotation=_f(form, "rotation", 0, int) if _f(form, "rotation", 0, int) in (0, 90, 180, 270) else 0, upper=bool(form.get("upper")))


@app.get("/pdf", response_class=HTMLResponse)
def pdf_page(request: Request):
    with db() as c:
        next_no = c.execute("SELECT COALESCE(MAX(no),0)+1 FROM tags").fetchone()[0]
    return render(request, "pdf.html", fonts=list_fonts(), next_no=next_no)


@app.post("/pdf")
async def pdf_create(request: Request):
    form = await request.form()
    imgs = []
    for f in form.getlist("files"):
        data = await f.read() if hasattr(f, "read") else b""
        if data and getattr(f, "filename", ""):
            imgs.append((f.filename, data))
    people = []
    for n, k in zip(form.getlist("names"), form.getlist("counts")):
        n = n.strip()
        if n and k.strip().isdigit() and int(k) > 0:
            people.append((n, min(int(k), 500)))
    if len(imgs) > 300:
        raise HTTPException(400, "Maximal 300 Bilder")
    mt = form.get("max_total", "")
    try:
        pdf, n, pages = make_pdf(
            imgs, _f(form, "width", 40, float), _f(form, "height", 40, float), repeat=_f(form, "repeat", 1, int),
            max_total=int(mt) if mt.strip().isdigit() else None, interleave=bool(form.get("interleave")),
            gap_mm=_f(form, "gap", 4, float), margin_mm=_f(form, "margin", 10, float),
            fit="fit" if form.get("fit") == "fit" else "fill", labels=bool(form.get("labels")), border=bool(form.get("border")),
            landscape_mode=bool(form.get("landscape_mode")), cycle=bool(form.get("cycle")), people=people or None, style=parse_style(form),
            num_start=_f(form, "num_start", 1, int) if form.get("num_on") else None, num_pos=form.get("num_pos") or "tl")
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(400, "Mindestens ein Bild konnte nicht gelesen werden (JPG/PNG/WebP verwenden).")
    return Response(pdf, media_type="application/pdf", headers={
        "Content-Disposition": "inline; filename=weihnachtszauber-bilder.pdf", "X-Bilder": str(n), "X-Seiten": str(pages)})


@app.post("/pdf/vorschau")
async def pdf_preview(request: Request):
    """PNG-Vorschau einer Zelle (erstes Bild + Name) mit den aktuellen Einstellungen."""
    form = await request.form()
    f = form.get("files")
    data = await f.read() if hasattr(f, "read") else None
    try:
        png = make_preview(data or None, _f(form, "width", 40, float), _f(form, "height", 40, float), (form.get("preview_name") or "").strip() or None,
                           parse_style(form), fit="fit" if form.get("fit") == "fit" else "fill", border=bool(form.get("border")),
                           number=_f(form, "num_start", 1, int) if form.get("num_on") else None, num_pos=form.get("num_pos") or "tl")
    except Exception as e:
        raise HTTPException(400, f"Vorschau nicht möglich: {e}")
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


security.install(app)
_include_features()
from .features import fehler as _fehler
_fehler.install(app)
