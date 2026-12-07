"""Aufräum-Ansicht: unbenutzte und doppelte Sounds, leere Sticker, verwaiste Dateien – gezielt löschen."""
import hashlib

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..common import register_tool, render, sounds_sorted
from ..db import AUDIO_DIR, db

router = APIRouter()
register_tool("/aufraeumen", "🧹", "Aufräumen", "Unbenutzte/doppelte Sounds, leere Sticker, verwaiste Dateien")


def _fill_hashes(c):
    for s in c.execute("SELECT id, filename FROM sounds WHERE sha1 IS NULL").fetchall():
        f = AUDIO_DIR / s["filename"]
        if f.exists():
            c.execute("UPDATE sounds SET sha1=? WHERE id=?", (hashlib.sha1(f.read_bytes()).hexdigest(), s["id"]))


def overview(c):
    _fill_hashes(c)
    used = {r["id"]: r["n"] for r in c.execute("SELECT s.id, COUNT(t.token) n FROM sounds s LEFT JOIN tags t ON t.sound_id=s.id GROUP BY s.id")}
    sounds = sounds_sorted(c)
    unused = [s for s in sounds if not used[s["id"]]]
    groups = {}
    for s in sounds:
        if s["sha1"]:
            groups.setdefault(s["sha1"], []).append(s)
    dup_groups = [g for g in groups.values() if len(g) > 1]
    empty_tags = c.execute("SELECT * FROM tags WHERE sound_id IS NULL ORDER BY no").fetchall()
    known = {s["filename"] for s in sounds}
    orphans = sorted(f.name for f in AUDIO_DIR.glob("*") if f.is_file() and f.name not in known)
    return {"unused": unused, "dup_groups": dup_groups, "used": used, "empty_tags": empty_tags, "orphans": orphans}


@router.get("/aufraeumen", response_class=HTMLResponse)
def page(request: Request, msg: str = ""):
    with db() as c:
        o = overview(c)
    return render(request, "aufraeumen.html", o=o, msg=msg)


@router.post("/aufraeumen/loeschen")
async def delete(request: Request):
    form = await request.form()
    n = {"s": 0, "t": 0, "f": 0}
    with db() as c:
        for sid in form.getlist("sounds"):
            r = c.execute("SELECT s.filename, (SELECT COUNT(*) FROM tags t WHERE t.sound_id=s.id) used FROM sounds s WHERE id=?", (sid,)).fetchone()
            if r and not r["used"]:  # nur unbenutzte Sounds löschen
                (AUDIO_DIR / r["filename"]).unlink(missing_ok=True)
                c.execute("DELETE FROM sounds WHERE id=?", (sid,)); n["s"] += 1
        for token in form.getlist("tags"):
            if c.execute("SELECT 1 FROM tags WHERE token=? AND sound_id IS NULL", (token,)).fetchone():  # nur Sticker ohne Sound
                c.execute("DELETE FROM plays WHERE token=?", (token,)); c.execute("DELETE FROM tags WHERE token=?", (token,)); n["t"] += 1
        known = {r["filename"] for r in c.execute("SELECT filename FROM sounds")}
        for name in form.getlist("files"):
            f = AUDIO_DIR / name.split("/")[-1]
            if name and f.is_file() and f.name not in known:  # nur Dateien ohne Datenbankeintrag
                f.unlink(); n["f"] += 1
    return RedirectResponse(f"/aufraeumen?msg={n['s']}+Sounds,+{n['t']}+Sticker,+{n['f']}+Dateien+gelöscht", status_code=303)
