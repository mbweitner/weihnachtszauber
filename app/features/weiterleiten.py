"""Weiterleitung im WLAN per UDP-Broadcast.

Jeder Server meldet sich alle 10 s per UDP-Broadcast ("hier bin ich: http://IP:Port"). Ein Server, bei dem
"Weiterleiten" eingeschaltet ist (z. B. der Laptop mit der alten Adresse auf den Stickern), hört mit: Meldet sich ein
anderer Server (z. B. das Handy), schickt er Sticker-Aufrufe (/t/<Token>) per Redirect dorthin. Ohne anderen Server
antwortet er selbst. Das ersetzt keine feste IP: Der Server mit der alten Adresse muss dafür selbst laufen.
"""
import ipaddress
import json
import os
import secrets
import socket
import threading
import time
from urllib.parse import urlsplit

from fastapi import APIRouter, Form
from fastapi.responses import RedirectResponse

from .. import db as database
from ..db import db

router = APIRouter()
PORT = 48765
FRESH = 45  # Sekunden, wie lange eine Meldung gilt
INSTANCE = secrets.token_hex(4)
peers = {}  # id -> (url, zeitstempel)
_started = False


def private_url(url):
    """Nur http-Adressen im privaten Netz (verhindert, dass eine fremde Meldung auf das Internet umleitet)."""
    u = urlsplit(url or "")
    try:
        return u.scheme == "http" and ipaddress.ip_address(u.hostname).is_private
    except ValueError:
        return False


def record(data, addr_ip=None):
    """Verarbeitet eine empfangene Meldung (auch für Tests)."""
    try:
        m = json.loads(data)
        if m.get("wz") != 1 or m.get("id") == INSTANCE or not private_url(m.get("url")):
            return False
        if addr_ip and urlsplit(m["url"]).hostname != addr_ip:  # Absender und genannte Adresse müssen übereinstimmen
            return False
        peers[m["id"]] = (m["url"].rstrip("/"), time.time())
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def current_peers():
    now = time.time()
    return [(i, u, round(now - t)) for i, (u, t) in peers.items() if now - t <= FRESH]


def enabled():
    with db() as c:
        return database.get_settings(c).get("forward") == "1"


def target():
    if not enabled():
        return None
    fresh = sorted(((t, u) for _, (u, t) in peers.items() if time.time() - t <= FRESH), reverse=True)
    return fresh[0][1] if fresh else None


def maybe_redirect(token, via):
    """Aus play_page: Redirect zum anderen Server, falls einer gemeldet ist (nie zweimal: ?via=)."""
    if via:
        return None
    t = target()
    return RedirectResponse(f"{t}/t/{token}?via={INSTANCE}", status_code=307) if t else None


def _announce():
    from ..main import lan_address
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    while True:
        try:
            s.sendto(json.dumps({"wz": 1, "id": INSTANCE, "url": lan_address()}).encode(), ("255.255.255.255", PORT))
        except OSError:
            pass
        time.sleep(10)


def _listen():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("0.0.0.0", PORT))
    except OSError:
        return
    while True:
        try:
            data, a = s.recvfrom(2048)
            record(data, a[0])
        except OSError:
            time.sleep(1)


def start():
    global _started
    if _started or os.environ.get("WZ_NO_BROADCAST") == "1":
        return
    _started = True
    for fn in (_announce, _listen):
        threading.Thread(target=fn, daemon=True, name="wz-" + fn.__name__).start()


@router.post("/umziehen/weiterleiten")
def toggle(forward: str = Form("")):
    with db() as c:
        database.set_setting(c, "forward", "1" if forward else "")
    return RedirectResponse("/umziehen?msg=Einstellung+gespeichert.", status_code=303)
