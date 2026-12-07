"""Prüfung: doppelt vergebene und nirgends vergebene Sounds, Sticker ohne Sound, fehlende Dateien, Lücken."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from ..common import register_tool, render, sounds_sorted
from ..db import AUDIO_DIR, db

router = APIRouter()
register_tool("/pruefen", "✅", "Prüfen", "Doppelte und nicht vergebene Zettel, Sticker ohne Sound")


def problems(c):
    sounds = sounds_sorted(c)
    users = {}
    for t in c.execute("SELECT token, sound_id, recipient, written_at FROM tags"):
        users.setdefault(t["sound_id"], []).append(t)
    dup, unused, missing = [], [], []
    for s in sounds:
        u = users.get(s["id"], [])
        if len(u) > 1:
            dup.append((s, u))
        if not u:
            unused.append(s)
        if not (AUDIO_DIR / s["filename"]).exists():
            missing.append(s)
    no_sound = users.get(None, [])
    unwritten = [t for k, v in users.items() if k is not None for t in v if not t["written_at"]]
    gaps = []  # Zettelnummern, die zwischen kleinster und größter Nummer eines Namens fehlen
    by_name = {}
    for s in sounds:
        if s["kind"] == "zettel" and s["number"] is not None:
            by_name.setdefault(s["name"] or "(ohne Name)", set()).add(s["number"])
    for name, nums in sorted(by_name.items()):
        miss = [n for n in range(min(nums), max(nums) + 1) if n not in nums]
        if miss:
            gaps.append((name, miss))
    return {"dup": dup, "unused": unused, "missing": missing, "no_sound": no_sound, "unwritten": unwritten, "gaps": gaps,
            "count": len(dup) + len(missing) + len(no_sound) + len(unwritten)}


@router.get("/pruefen", response_class=HTMLResponse)
def page(request: Request):
    with db() as c:
        p = problems(c)
    return render(request, "pruefen.html", p=p)
