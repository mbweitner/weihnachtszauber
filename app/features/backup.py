"""Datensicherung: Datenbank + Sounds als ZIP exportieren und wieder einspielen."""
import io
import json
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from starlette.background import BackgroundTask

from .. import db as database
from ..common import register_tool, render

router = APIRouter()
register_tool("/sicherung", "💾", "Datensicherung", "Export/Import von Datenbank und Sounds")
DB_NAME = "weihnachtszauber.db"


def build_backup(dest: Path):
    """Schreibt ein konsistentes ZIP (DB per sqlite-Backup-API + alle Audiodateien) nach dest."""
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp) / DB_NAME
        src, dst = sqlite3.connect(database.DB_PATH), sqlite3.connect(snap)
        src.backup(dst); src.close(); dst.close()
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_STORED) as z:
            z.write(snap, DB_NAME)
            n = 0
            for f in sorted(database.AUDIO_DIR.glob("*")):
                if f.is_file():
                    z.write(f, f"audio/{f.name}"); n += 1
            z.writestr("info.json", json.dumps({"erstellt": datetime.now().isoformat(timespec="seconds"), "audio_dateien": n}))


@router.get("/sicherung", response_class=HTMLResponse)
def page(request: Request, msg: str = "", err: str = ""):
    kept = sorted(database.DATA_DIR.glob("sicherung-vor-import-*.zip"), reverse=True)
    return render(request, "sicherung.html", msg=msg, err=err, kept=[k.name for k in kept])


@router.get("/sicherung.zip")
def download():
    tmp = Path(tempfile.mkstemp(suffix=".zip")[1])
    build_backup(tmp)
    name = f"weihnachtszauber-sicherung-{datetime.now():%Y-%m-%d_%H%M}.zip"
    return FileResponse(tmp, media_type="application/zip", filename=name, background=BackgroundTask(tmp.unlink, missing_ok=True))


@router.get("/sicherung/behalten/{name}")
def download_kept(name: str):
    f = database.DATA_DIR / Path(name).name
    if not f.name.startswith("sicherung-vor-import-") or not f.exists():
        raise HTTPException(404)
    return FileResponse(f, media_type="application/zip", filename=f.name)


@router.post("/sicherung/import")
async def restore(file: UploadFile = File(...), confirm: str = Form("")):
    if not confirm:
        return RedirectResponse("/sicherung?err=Bitte+die+Bestätigung+ankreuzen", status_code=303)
    data = await file.read()
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = z.namelist()
        # nur erwartete Namen zulassen (Schutz vor manipulierten ZIPs)
        bad = [n for n in names if n not in (DB_NAME, "info.json") and not (n.startswith("audio/") and "/" not in n[6:] and n[6:] not in ("", ".", ".."))]
        if DB_NAME not in names or bad:
            raise ValueError("Das ist keine Weihnachtszauber-Sicherung.")
        with tempfile.TemporaryDirectory() as tmp:
            dbfile = Path(tmp) / DB_NAME
            dbfile.write_bytes(z.read(DB_NAME))
            chk = sqlite3.connect(dbfile)
            tables = {r[0] for r in chk.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            chk.close()
            if not {"sounds", "tags"} <= tables:
                raise ValueError("Die Datenbank in der Sicherung ist unvollständig.")
            # Sicherheitskopie des aktuellen Stands
            keep = database.DATA_DIR / f"sicherung-vor-import-{datetime.now():%Y%m%d-%H%M%S}.zip"
            build_backup(keep)
            # einspielen: Audio ersetzen, dann Datenbank
            new_audio = Path(tmp) / "audio"; new_audio.mkdir()
            for n in names:
                if n.startswith("audio/") and n[6:]:
                    (new_audio / n[6:]).write_bytes(z.read(n))
            shutil.rmtree(database.AUDIO_DIR, ignore_errors=True)
            shutil.copytree(new_audio, database.AUDIO_DIR)
            shutil.copyfile(dbfile, database.DB_PATH)
        database.init()  # ältere Sicherungen auf aktuellen Stand migrieren
    except (zipfile.BadZipFile, ValueError, sqlite3.DatabaseError) as e:
        return RedirectResponse(f"/sicherung?err={e if not isinstance(e, zipfile.BadZipFile) else 'Keine gültige ZIP-Datei'}", status_code=303)
    return RedirectResponse("/sicherung?msg=Sicherung+eingespielt.+Die+vorherigen+Daten+liegen+als+Kopie+bereit.", status_code=303)
