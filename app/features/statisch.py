"""Statischer Export: alle Sticker-Seiten + Audiodateien als ZIP für einen beliebigen Webspace (kein Server nötig).

Gedacht für Geschenke außerhalb des Heimnetzes. Die Adresse (Einstellungen → Adresse des Servers) muss dort liegen,
wo die Dateien später gehostet werden – sie steht fest auf den Stickern.
"""
import hashlib
import json
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse
from starlette.background import BackgroundTask

from .. import db as database
from ..common import HERE, greeting_for, register_tool, render, templates, unlock_date
from ..db import AUDIO_DIR, db

router = APIRouter()
register_tool("/statisch", "🌐", "Statischer Export", "Sticker-Seiten + Audio als ZIP für Webspace (außerhalb des Heimnetzes)")

README = """Weihnachtszauber - statischer Export ({ts})

Inhalt:
  index.html, 404.html      freundliche Standardseiten
  t/<token>/index.html      eine Seite je Sticker
  audio/                    die Sprachdateien (neutrale Dateinamen)
  assets/style.css          gemeinsames Aussehen

Hosting:
  Den gesamten Inhalt auf einen Webspace mit HTTPS laden (z. B. GitHub Pages, Netlify, Cloudflare Pages,
  eigener Webserver). Die Adresse muss exakt der Adresse entsprechen, die auf den Stickern steht:
    {base}
  (Einstellungen -> "Adresse des Servers"; VOR dem Beschreiben der Sticker festlegen.)

Wichtig:
  - Jeder, der den Link eines Stickers kennt, kann die Sprachnachricht abrufen. Die Token sind zufaellig und
    nicht erratbar, aber nicht geheim, sobald jemand den Sticker scannt.
  - Es ist ein Schnappschuss: Nach Aenderungen (neue Zuordnung, neue Sounds) neu exportieren und hochladen.
  - Statistik, Scan-Protokoll und Server-Wiedergabe gibt es hier nicht. Abspiel-Sperre und
    "Begruessung beim ersten Mal" funktionieren im Browser des Beschenkten.
"""


def build_static(dest: Path):
    """Schreibt das ZIP nach dest; gibt (Sticker-Seiten, Audiodateien) zurück."""
    with db() as c:
        s = database.get_settings(c)
        base = (s["base_url"] or "").rstrip("/")
        tags = c.execute("""SELECT t.*, so.id AS sid, so.filename, so.kind, so.name FROM tags t JOIN sounds so ON so.id=t.sound_id ORDER BY t.no""").fetchall()
        greet = {}
        env = templates.env
        audio, pages = {}, 0

        def audio_name(row):
            f = AUDIO_DIR / row["filename"]
            if not f.exists():
                return None
            if row["id"] not in audio:
                h = hashlib.sha1(f.read_bytes()).hexdigest()[:16]
                audio[row["id"]] = (f"audio/{h}{f.suffix.lower()}", f)
            return audio[row["id"]][0]

        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            tpl = env.get_template("static_play.html")
            for t in tags:
                main = c.execute("SELECT * FROM sounds WHERE id=?", (t["sid"],)).fetchone()
                main_url = audio_name(main)
                if not main_url:
                    continue
                queue = [f"{base}/{main_url}"]
                g = greeting_for(c, main) if s["greet_first"] == "1" else None
                greet_url = audio_name(g) if g else None
                if greet_url:
                    queue.insert(0, f"{base}/{greet_url}")
                z.writestr(f"t/{t['token']}/index.html", tpl.render(
                    token=t["token"], queue_json=json.dumps(queue), unlock=unlock_date(t, s) or "", base=base, has_greeting=bool(greet_url)))
                pages += 1
            written = set()
            for name, f in audio.values():
                if name not in written:  # gleicher Inhalt = gleiche Datei
                    z.write(f, name); written.add(name)
            z.write(HERE / "static" / "style.css", "assets/style.css")
            z.writestr("index.html", env.get_template("static_index.html").render(base=base, title="Weihnachtszauber", text="Halte einen Sticker ans Handy, dann spricht das Geschenk."))
            z.writestr("404.html", env.get_template("static_index.html").render(base=base, title="Hier ist nichts zu finden", text="Halte den Sticker bitte noch einmal ans Handy."))
            z.writestr("LIESMICH.txt", README.format(ts=datetime.now().strftime("%d.%m.%Y %H:%M"), base=base or "(noch nicht festgelegt!)"))
    return pages, len({n for n, _ in audio.values()})


@router.get("/statisch", response_class=HTMLResponse)
def page(request: Request):
    with db() as c:
        n = c.execute("SELECT COUNT(*) FROM tags WHERE sound_id IS NOT NULL").fetchone()[0]
    return render(request, "statisch.html", n=n)


@router.get("/statisch.zip")
def download():
    tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
    build_static(tmp)
    return FileResponse(tmp, media_type="application/zip", filename="weihnachtszauber-statisch.zip", background=BackgroundTask(tmp.unlink, missing_ok=True))


if __name__ == "__main__":  # python -m app.features.statisch ziel.zip
    database.init()
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "weihnachtszauber-statisch.zip")
    p, a = build_static(out)
    print(f"{out}: {p} Sticker-Seiten, {a} Audiodateien")
