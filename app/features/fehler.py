"""Freundliche Fehlerseiten für Beschenkte (statt Rohtext/JSON), nur für Browser-Seitenaufrufe."""
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..common import templates


TEXTS = {
    404: ("🎅", "Hier ist nichts zu finden", "Diese Seite gibt es nicht. Halte den Sticker bitte noch einmal ans Handy."),
    403: ("🎁", "Noch ein bisschen Geduld", "Dieses Geschenk ist noch nicht freigeschaltet."),
}
DEFAULT = ("🎄", "Hoppla, da ist etwas schiefgelaufen", "Bitte versuche es gleich noch einmal. Wenn es nicht klappt, frag den Weihnachtsmann oder das Christkind.")


def wants_page(request):
    return (request.method == "GET" and "text/html" in request.headers.get("accept", "")
            and not request.url.path.startswith(("/api/", "/audio/", "/static/")))


def page(request, status):
    icon, title, text = TEXTS.get(status, DEFAULT)
    return templates.TemplateResponse(request, "fehler.html", {"icon": icon, "title": title, "text": text, "status": status, "settings": None, "bare": True}, status_code=status)


def install(app):
    @app.exception_handler(StarletteHTTPException)
    async def _http(request, exc):
        return page(request, exc.status_code) if wants_page(request) else await http_exception_handler(request, exc)

    @app.exception_handler(RequestValidationError)
    async def _validation(request, exc):
        return page(request, 400) if wants_page(request) else await request_validation_exception_handler(request, exc)

    @app.exception_handler(Exception)
    async def _any(request, exc):
        if wants_page(request):
            return page(request, 500)
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail": "Interner Fehler"}, status_code=500)
