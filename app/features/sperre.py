"""Abspiel-Sperre: Freigabe-Datum für alle Sticker auf einmal setzen/entfernen."""
from datetime import date

from fastapi import APIRouter, Form
from fastapi.responses import RedirectResponse

from ..db import db

router = APIRouter()


@router.post("/tags/freigabe-alle")
def set_all(date_: str = Form("", alias="date"), clear: str = Form("")):
    value = None
    if not clear and date_.strip():
        try:
            value = date.fromisoformat(date_.strip()).isoformat()
        except ValueError:
            return RedirectResponse("/tags", status_code=303)
    with db() as c:
        c.execute("UPDATE tags SET unlock_date=?", (value,))
    return RedirectResponse("/tags", status_code=303)
