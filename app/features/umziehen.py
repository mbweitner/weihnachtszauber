"""Server umziehen: Laptop <-> Handy <-> anderer PC, ohne Sticker neu zu beschreiben.

Auf jedem Sticker steht eine feste Adresse (http://IP:Port/t/TOKEN). Beim Umzug bleibt der Token erhalten (Datensicherung);
nur die Adresse muss wieder auf den neuen Server zeigen. Diese Seite zeigt, welche Adressen auf den Stickern stehen,
ob der Server gerade dort erreichbar ist, und was dafür am Router/Handy einzustellen ist.
"""
import json
from urllib.parse import urlsplit

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import db as database
from ..common import ANDROID, register_tool, render
from ..db import db

router = APIRouter()
register_tool("/umziehen", "🚚", "Server umziehen", "Laptop ↔ Handy: Sicherung, Adresse der Sticker prüfen, feste IP")


def origin(url):
    u = urlsplit(url or "")
    return f"{u.scheme}://{u.netloc}" if u.scheme and u.netloc else ""


def analyse(current):
    """Gruppiert die Sticker nach der Adresse, die auf ihnen steht, und vergleicht mit der aktuellen Server-Adresse."""
    with db() as c:
        s = database.get_settings(c)
        rows = c.execute("SELECT url FROM tags").fetchall()
    groups, unknown = {}, 0
    for r in rows:
        o = origin(r["url"])
        if o:
            groups[o] = groups.get(o, 0) + 1
        else:
            unknown += 1
    items = []
    for o, n in sorted(groups.items(), key=lambda x: -x[1]):
        u = urlsplit(o)
        items.append({"origin": o, "count": n, "ok": o == current, "host": u.hostname, "port": u.port or (443 if u.scheme == "https" else 80),
                      "https": u.scheme == "https", "same_host": u.hostname == urlsplit(current).hostname,
                      "same_port": (u.port or 80) == (urlsplit(current).port or 80)})
    return {"current": current, "configured": s["base_url"], "groups": items, "unknown": unknown, "total": len(rows),
            "problem": any(not g["ok"] for g in items)}


@router.get("/api/umziehen")
def api(request: Request):
    from ..main import lan_address
    return analyse(lan_address())


@router.get("/umziehen", response_class=HTMLResponse)
def page(request: Request, msg: str = ""):
    from ..main import lan_address
    cur = lan_address()
    a = analyse(cur)
    goal = a["configured"] or (a["groups"][0]["origin"] if a["groups"] else cur)
    ziel = json.dumps({"url": cur}, indent=2)
    from . import weiterleiten
    return render(request, "umziehen.html", a=a, goal=goal, ziel=ziel, msg=msg, android=ANDROID, forward=weiterleiten.enabled(),
                  peers=weiterleiten.current_peers(), me=weiterleiten.INSTANCE)


@router.post("/umziehen/adresse-uebernehmen")
def adopt():
    """Stellt 'Adresse des Servers' auf die Adresse, die die meisten vorhandenen Sticker tragen (neue Sticker passen dann dazu)."""
    from ..main import lan_address
    a = analyse(lan_address())
    if a["groups"]:
        with db() as c:
            database.set_setting(c, "base_url", a["groups"][0]["origin"])
    return RedirectResponse("/umziehen?msg=Adresse+der+Sticker+übernommen.+Neue+Sticker+bekommen+dieselbe+Adresse.", status_code=303)
