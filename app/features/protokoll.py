"""Scan-Protokoll: wann welcher Sticker gescannt/abgespielt wurde – und welche Geschenke schon geöffnet sind."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from ..common import register_tool, render
from ..db import db

router = APIRouter()
register_tool("/protokoll", "🕒", "Scan-Protokoll", "Wann welcher Sticker gescannt wurde, welche Geschenke schon geöffnet sind")

OUTCOME = {"ok": "gescannt", "gesperrt": "gescannt (noch gesperrt)", "leer": "gescannt (ohne Sound)", "unbekannt": "unbekannter Sticker"}


@router.get("/protokoll", response_class=HTMLResponse)
def page(request: Request, token: str = "", limit: int = 200):
    with db() as c:
        ev = []
        q = ("SELECT s.token, datetime(s.ts,'localtime') AS ts, s.outcome AS what, NULL AS via, t.recipient, t.gift, so.label "
             "FROM scans s LEFT JOIN tags t ON t.token=s.token LEFT JOIN sounds so ON so.id=t.sound_id")
        qp = ("SELECT p.token, datetime(p.ts,'localtime') AS ts, 'abgespielt' AS what, p.via, t.recipient, t.gift, so.label "
              "FROM plays p LEFT JOIN tags t ON t.token=p.token LEFT JOIN sounds so ON so.id=p.sound_id")
        args = []
        if token:
            q += " WHERE s.token=?"; qp += " WHERE p.token=?"; args = [token]
        rows = c.execute(f"SELECT * FROM ({q} UNION ALL {qp}) ORDER BY ts DESC LIMIT ?", args * 2 + [max(1, min(limit, 2000))]).fetchall()
        opened = c.execute("""SELECT t.token, t.recipient, t.gift, so.label, MIN(datetime(s.ts,'localtime')) AS first, COUNT(s.id) AS n
            FROM tags t LEFT JOIN scans s ON s.token=t.token AND s.outcome='ok' LEFT JOIN sounds so ON so.id=t.sound_id
            WHERE t.sound_id IS NOT NULL GROUP BY t.token ORDER BY first IS NULL, first DESC""").fetchall()
    return render(request, "protokoll.html", rows=rows, opened=opened, token=token, OUTCOME=OUTCOME)
