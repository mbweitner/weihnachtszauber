"""Packliste: pro Person alle Geschenke mit zugeordnetem Zettel, als Ausdruck für das Verpacken."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from ..common import register_tool, render
from ..db import db

router = APIRouter()
register_tool("/packliste", "📋", "Packliste", "Ausdruck pro Person: Geschenke, Zettel, Sticker-Nr.")


@router.get("/packliste", response_class=HTMLResponse)
def page(request: Request, name: str = "", seite: str = ""):
    with db() as c:
        rows = c.execute("""SELECT t.*, s.label, s.kind, s.name AS sname FROM tags t LEFT JOIN sounds s ON s.id=t.sound_id
                            ORDER BY t.no""").fetchall()
    groups = {}
    for t in rows:
        who = (t["recipient"] or t["sname"] or "").strip() or "(ohne Empfänger)"
        groups.setdefault(who, []).append(t)
    people = sorted(groups, key=lambda x: (x.startswith("("), x.lower()))
    if name:
        people = [p for p in people if p == name]
    return render(request, "packliste.html", groups={p: groups[p] for p in people}, all_people=sorted(g for g in groups), selected=name, seite=bool(seite))
