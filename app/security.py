"""Öffentlicher Modus (WZ_MODE=public) und optionaler Passwortschutz der Verwaltung.

Öffentlicher Modus: Es sind nur die Abspielseite eines Stickers (/t/<token>), deren Audiodatei und das
Zählen des Abspielens erreichbar. Alles andere (Verwaltung, Import, Backup, PDF, Statistik …) gibt 404.
Der Dienst lauscht nur auf 127.0.0.1; ein Tunnel (Tailscale Funnel / Cloudflare) leitet dorthin weiter.

Verwaltungsmodus mit Passwort: Ist WZ_ADMIN_PASSWORD gesetzt, verlangt jede Seite außer der Abspielseite
eines Stickers ein Passwort (HTTP Basic, Benutzername egal).
"""
import base64
import hmac
import os
import re
import time
from collections import deque

from fastapi.responses import PlainTextResponse

PUBLIC = os.environ.get("WZ_MODE", "").strip().lower() == "public"
ADMIN_PASSWORD = os.environ.get("WZ_ADMIN_PASSWORD", "")

TOKEN = r"[A-Za-z0-9]{1,64}"
PUBLIC_ROUTES = [  # (Methode, Muster)
    ("GET", re.compile(rf"^/t/{TOKEN}$")),
    ("POST", re.compile(rf"^/t/{TOKEN}/gespielt$")),
    ("GET", re.compile(rf"^/t/{TOKEN}/a/\d{{1,9}}$")),
    ("GET", re.compile(r"^/static/[\w.\-/]+$")),
    ("GET", re.compile(r"^/robots\.txt$")),
]

# Grenzen (pro Besucher-IP bzw. insgesamt)
LIMIT_REQ = (60, 60)        # 60 Anfragen pro 60 s je IP
LIMIT_MISS = (10, 600)      # 10 unbekannte Tokens pro 10 min je IP
LIMIT_MISS_ALL = (200, 3600)  # 200 unbekannte Tokens pro Stunde insgesamt (falls IPs gefälscht werden)

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                               "img-src 'self' data:; media-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
}


class Window:
    """Gleitendes Zeitfenster: höchstens n Ereignisse in s Sekunden."""
    def __init__(self, limit):
        self.n, self.s = limit
        self.items = {}

    def _clean(self, key, now):
        q = self.items.setdefault(key, deque())
        while q and q[0] <= now - self.s:
            q.popleft()
        return q

    def full(self, key, now=None):
        now = now or time.monotonic()
        return len(self._clean(key, now)) >= self.n

    def add(self, key, now=None):
        now = now or time.monotonic()
        self._clean(key, now).append(now)
        if len(self.items) > 5000:  # Speicher begrenzen
            for k in [k for k, q in self.items.items() if not q or q[-1] <= now - self.s]:
                del self.items[k]


def _allowed(method, path):
    return any(m == method and p.match(path) for m, p in PUBLIC_ROUTES)


def _password_ok(request):
    h = request.headers.get("authorization", "")
    if not h.lower().startswith("basic "):
        return False
    try:
        pw = base64.b64decode(h[6:]).decode("utf-8").partition(":")[2]
    except Exception:
        return False
    return hmac.compare_digest(pw.encode(), ADMIN_PASSWORD.encode())


def install(app):
    req_w, miss_w, miss_all = Window(LIMIT_REQ), Window(LIMIT_MISS), Window(LIMIT_MISS_ALL)

    @app.middleware("http")
    async def guard(request, call_next):
        path, method = request.url.path, request.method
        if PUBLIC:
            if not _allowed(method, path):
                return PlainTextResponse("Nicht gefunden", status_code=404, headers=HEADERS)
            if path == "/robots.txt":
                return PlainTextResponse("User-agent: *\nDisallow: /\n", headers=HEADERS)
            ip = request.client.host if request.client else "?"
            if req_w.full(ip) or miss_w.full(ip) or miss_all.full("alle"):
                return PlainTextResponse("Zu viele Anfragen. Bitte warte einen Moment.", status_code=429,
                                         headers={**HEADERS, "Retry-After": "60"})
            req_w.add(ip)
            r = await call_next(request)
            if r.status_code == 404 and path.startswith("/t/"):
                miss_w.add(ip)
                miss_all.add("alle")
        else:
            public_page = path.startswith("/t/") or path.startswith("/static/")
            if ADMIN_PASSWORD and not (public_page and not request.query_params.get("admin")) and not _password_ok(request):
                return PlainTextResponse("Passwort nötig", status_code=401, headers={"WWW-Authenticate": 'Basic realm="Weihnachtszauber"'})
            r = await call_next(request)
        if PUBLIC:
            for k, v in HEADERS.items():
                r.headers[k] = v
            if path.startswith("/t/") and "/a/" not in path:
                r.headers["Cache-Control"] = "no-store"
        return r
