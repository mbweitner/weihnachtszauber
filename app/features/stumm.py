"""Stumm-Schalter für den Server-Lautsprecher (z. B. nachts)."""
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from .. import db as database
from .. import player
from ..db import db

router = APIRouter()


@router.post("/stumm")
def toggle(request: Request):
    with db() as c:
        on = database.get_settings(c)["server_mute"] != "1"
        database.set_setting(c, "server_mute", "1" if on else "")
    if on:
        player.stop()  # laufenden Ton sofort beenden
    ref = request.headers.get("referer", "")
    back = "/" + ref.split("/", 3)[3] if ref.count("/") >= 3 else "/"
    return RedirectResponse(back if back.startswith("/") and not back.startswith("//") else "/", status_code=303)
