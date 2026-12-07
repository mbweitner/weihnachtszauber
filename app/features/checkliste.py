"""Test-Checkliste: führt Schritt für Schritt durch Zertifikat, Android-Schreiben, iPhone-Scannen und Server-Wiedergabe."""
import shutil
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from .. import db as database
from ..common import register_tool, render
from ..db import db

router = APIRouter()
register_tool("/checkliste", "🧭", "Test-Checkliste", "Schritt für Schritt: Zertifikat, Android, iPhone, Server-Ton")


def health(request):
    from ..main import lan_address
    with db() as c:
        s = database.get_settings(c)
        n_sounds = c.execute("SELECT COUNT(*) FROM sounds").fetchone()[0]
        n_tags = c.execute("SELECT COUNT(*) FROM tags").fetchone()[0]
        n_written = c.execute("SELECT COUNT(*) FROM tags WHERE written_at IS NOT NULL").fetchone()[0]
        n_played = c.execute("SELECT COUNT(DISTINCT token) FROM plays").fetchone()[0]
        n_scanned = c.execute("SELECT COUNT(DISTINCT token) FROM scans WHERE outcome='ok'").fetchone()[0]
        first_sound = c.execute("SELECT id FROM sounds ORDER BY id LIMIT 1").fetchone()
    base = (s["base_url"] or "").rstrip("/")
    return {
        "cert": Path("certs/cert.pem").exists() and Path("certs/key.pem").exists(),
        "ca": Path("certs/rootCA.pem").exists(),
        "lan": lan_address(), "base_url": base,
        "base_ok": bool(base) and "localhost" not in base and "127.0.0.1" not in base and "testserver" not in base,
        "base_https": base.startswith("https://"),
        "sounds": n_sounds, "tags": n_tags, "written": n_written, "played": n_played, "scanned": n_scanned,
        "player": shutil.which("mpv") or shutil.which("ffplay"), "ffmpeg": bool(shutil.which("ffmpeg")),
        "output": s["output"], "first_sound": first_sound["id"] if first_sound else None,
    }


@router.get("/api/health")
def api_health(request: Request):
    return health(request)


@router.get("/checkliste", response_class=HTMLResponse)
def page(request: Request):
    return render(request, "checkliste.html", h=health(request))
