from fastapi.testclient import TestClient

from helpers import upload

HTML = {"accept": "text/html"}


def test_friendly_404_for_browsers_but_json_for_api(client):
    r = client.get("/gibt-es-nicht", headers=HTML)
    assert r.status_code == 404 and "Hier ist nichts zu finden" in r.text and "Nochmal versuchen" in r.text
    assert "Traceback" not in r.text
    j = client.get("/api/tags/x")  # API bleibt JSON
    assert j.status_code == 404 and j.json()["bekannt"] is False
    assert client.get("/audio/999").status_code == 404 and "Hier ist" not in client.get("/audio/999", headers=HTML).text


def test_friendly_500(client):
    import app.main as m
    @m.app.get("/boom")
    def boom():
        raise RuntimeError("kaputt")
    with TestClient(m.app, raise_server_exceptions=False) as c:
        r = c.get("/boom", headers=HTML)
        assert r.status_code == 500 and "etwas schiefgelaufen" in r.text and "kaputt" not in r.text
        assert c.get("/boom").json() == {"detail": "Interner Fehler"}


def test_player_has_error_hint(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    page = client.get(f"/t/{t}").text
    assert 'id="playerr"' in page and "lässt sich gerade nicht abspielen" in page


def test_pdf_form_has_id_for_script(client):
    # Das Script der PDF-Seite darf nicht das erste <form> der Seite (Kopfzeile) greifen
    t = client.get("/pdf").text
    assert 'id="pdfform"' in t and "getElementById('pdfform')" in t
