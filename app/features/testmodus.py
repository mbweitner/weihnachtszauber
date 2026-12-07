"""Testmodus: Abspielen zählt nicht, Sperren sind aus."""
from fastapi import APIRouter, Form
from fastapi.responses import RedirectResponse

from .. import db as database
from ..db import db

router = APIRouter()


@router.post("/testmodus")
def toggle(on: str = Form("0")):
    with db() as c:
        database.set_setting(c, "test_mode", "1" if on == "1" else "")
    return RedirectResponse("/einstellungen", status_code=303)
