"""Lautstärke angleichen (ffmpeg loudnorm), optional beim Import oder nachträglich; Originale bleiben erhalten."""
import shutil
import subprocess
import tempfile
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import RedirectResponse

from .. import db as database
from ..db import AUDIO_DIR, db

router = APIRouter()
FILTER = "loudnorm=I=-16:TP=-1.5:LRA=11"  # EBU R128, gut für Sprache am Handy


def ffmpeg_ok():
    return shutil.which("ffmpeg") is not None


def normalize_file(path: Path) -> bool:
    """Gleicht die Datei in place an; die Originaldatei wird vorher einmalig in data/audio_original/ abgelegt."""
    if not ffmpeg_ok() or not path.exists():
        return False
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / ("out" + (path.suffix or ".mp3"))
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-af", FILTER, "-ar", "44100", "-b:a", "128k", str(out)],
                           capture_output=True, timeout=300)
        if r.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            return False
        database.ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
        orig = database.ORIGINAL_DIR / path.name
        if not orig.exists():
            shutil.copyfile(path, orig)
        shutil.copyfile(out, path)
    return True


@router.post("/sounds/angleichen")
def normalize_all():
    if not ffmpeg_ok():
        return RedirectResponse("/sounds?msg=ffmpeg+fehlt+(sudo+apt+install+ffmpeg)", status_code=303)
    n = 0
    with db() as c:
        for s in c.execute("SELECT id, filename FROM sounds WHERE normalized=0 OR normalized IS NULL").fetchall():
            if normalize_file(AUDIO_DIR / s["filename"]):
                c.execute("UPDATE sounds SET normalized=1 WHERE id=?", (s["id"],)); n += 1
    return RedirectResponse(f"/sounds?msg={n}+Sounds+angeglichen", status_code=303)


@router.post("/sounds/originale")
def restore_originals():
    n = 0
    with db() as c:
        for s in c.execute("SELECT id, filename FROM sounds WHERE normalized=1").fetchall():
            orig = database.ORIGINAL_DIR / s["filename"]
            if orig.exists():
                shutil.copyfile(orig, AUDIO_DIR / s["filename"])
                c.execute("UPDATE sounds SET normalized=0 WHERE id=?", (s["id"],)); n += 1
    return RedirectResponse(f"/sounds?msg={n}+Originale+wiederhergestellt", status_code=303)
