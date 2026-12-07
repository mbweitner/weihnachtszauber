import importlib
import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("WZ_DATA", str(tmp_path))
    import app.db, app.main
    importlib.reload(app.db); importlib.reload(app.main)
    with TestClient(app.main.app) as c:
        yield c


def upload(client, names):
    files = [("files", (n, b"ID3fake", "audio/mpeg")) for n in names]
    return client.post("/sounds/import", files=files, follow_redirects=False)


def test_parse():
    from app.naming import parse_filename
    assert parse_filename("Lian_zettel_5.mp3") == ("zettel", "Lian", 5)
    assert parse_filename("lea_Zettel_12.mp3") == ("zettel", "Lea", 12)
    assert parse_filename("begruessung.mp3") == ("begruessung", None, None)
    assert parse_filename("Begruessung_Levi.mp3") == ("begruessung", "Levi", None)
    assert parse_filename("abschluss.mp3")[0] == "abschluss"
    assert parse_filename("irgendwas.mp3")[0] == "sonstig"


def test_flow(client):
    upload(client, ["Lian_zettel_1.mp3", "Lian_zettel_2.mp3", "begruessung.mp3"])
    assert "Lian – Zettel 01" in client.get("/sounds").text
    ids = {s["label"]: s["id"] for s in client.get("/api/sounds").json()}
    a = ids["Lian – Zettel 01"]
    r = client.post("/api/tags", json={"sound_id": a, "note": "x"}).json()
    assert r["label"] == "Lian – Zettel 01" and "/t/" + r["token"] in r["url"]
    # Doppelvergabe nur mit Freigabe
    dup = client.post("/api/tags", json={"sound_id": a})
    assert dup.status_code == 409 and dup.json()["doppelt"]
    assert client.post("/api/tags", json={"sound_id": a, "allow_duplicate": True}).status_code == 200
    client.post(f"/api/tags/{r['token']}/geschrieben", json={"gesperrt": False})
    page = client.get(f"/t/{r['token']}")
    assert "Abspielen" in page.text and "/audio/" in page.text
    assert client.post(f"/t/{r['token']}/gespielt", data={"via": "handy"}).json()["ok"]
    assert "abgespielt" in client.get("/tags").text
    assert client.get("/audio/1").status_code == 200
    csv = client.get("/export.csv").text
    assert r["token"] in csv and "Zettel 01" in csv
    st = client.get("/statistik").text
    assert "Lian" in st and "2×" in st
    assert "kenne ich nicht" in client.get("/t/unbekannt").text
    assert client.get("/neu", follow_redirects=False).status_code == 303
    for p in ("/", "/schreiben", "/einstellungen"):
        assert client.get(p).status_code == 200


def test_reassign(client):
    upload(client, ["Lea_zettel_1.mp3", "Lea_zettel_2.mp3"])
    ids = [s["id"] for s in client.get("/api/sounds").json()]
    t1 = client.post("/api/tags", json={"sound_id": ids[0]}).json()["token"]
    t2 = client.post("/api/tags", json={}).json()["token"]
    assert client.post(f"/api/tags/{t2}/sound", json={"sound_id": ids[0]}).status_code == 409
    assert client.post(f"/api/tags/{t2}/sound", json={"sound_id": ids[1]}).json()["label"] == "Lea – Zettel 02"
    # eigenen Sound erneut setzen ist erlaubt
    assert client.post(f"/api/tags/{t1}/sound", json={"sound_id": ids[0], "note": "n"}).status_code == 200


def test_unassigned_and_server(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={}).json()["token"]
    assert "Hier ist noch nichts" in client.get(f"/t/{t}").text
    client.post(f"/tags/{t}/zuordnen", data={"sound_id": "1"})
    client.post("/einstellungen", data={"output": "server", "player_cmd": "true", "base_url": "https://x:1"})
    assert "Lautsprecher" in client.get(f"/t/{t}").text
    assert client.get("/export.csv").text.count("https://x:1/t/") == 1


def test_verbinden(client):
    r = client.get("/verbinden")
    assert r.status_code == 200 and "<svg" in r.text


def test_player_pause_stop(client):
    from app import player
    upload(client, ["abschluss.mp3"])
    assert client.get("/api/player").json()["status"] == "stopped"
    # sleep als Platzhalter-Player: pausieren (SIGSTOP), weiter, ersetzen, stoppen
    client.post("/einstellungen", data={"output": "server", "player_cmd": "sh -c 'sleep 30' x"})
    assert client.post("/sounds/1/testen").json()["ok"]
    first = player._proc.pid
    assert client.get("/api/player").json()["status"] == "playing"
    assert client.post("/api/player/pause").json()["status"] == "paused"
    assert client.post("/api/player/pause").json()["status"] == "playing"
    # neuer Titel ersetzt den laufenden
    client.post("/sounds/1/testen")
    assert player._proc.pid != first and player._proc.poll() is None
    assert client.post("/api/player/stop").json()["status"] == "stopped"
    assert client.get("/api/player").json()["status"] == "stopped"
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    page = client.get(f"/t/{t}").text
    assert "Nochmal" in page and 'id="stop"' in page


def test_tag_info_and_pdf(client):
    from PIL import Image
    import io
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1, "note": "n"}).json()["token"]
    d = client.get(f"/api/tags/{t}").json()
    assert d["bekannt"] and d["sound"] == "Abschluss" and d["note"] == "n"
    assert client.get("/api/tags/nix").status_code == 404
    assert client.get("/schreiben").status_code == 200 and client.get("/pdf").status_code == 200
    def png(c):
        b = io.BytesIO(); Image.new("RGB", (120, 80), c).save(b, "PNG"); return b.getvalue()
    files = [("files", ("a.png", png("red"), "image/png")), ("files", ("b.png", png("blue"), "image/png"))]
    r = client.post("/pdf", files=files, data={"width": "50", "height": "50", "repeat": "30", "max_total": "50"})
    assert r.status_code == 200 and r.content.startswith(b"%PDF") and r.headers["x-bilder"] == "50"
    bad = client.post("/pdf", files=files, data={"width": "500", "height": "500"})
    assert bad.status_code == 400


def test_easter_egg_tree(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    page = client.get(f"/t/{t}").text
    assert 'id="tree"' in page and "location.href='/'" in page
    assert 'href="/"' not in page  # kein sichtbarer Link zur Verwaltung


def test_pdf_cycle_and_names(client):
    from PIL import Image
    import io
    from app.pdf import build_items
    assert [i for i, _ in build_items(3, 1, 8, False, True)] == [0, 1, 2, 0, 1, 2, 0, 1]
    assert build_items(2, 1, None, False, False, [("A", 2), ("B", 1)]) == [(0, "A"), (1, "A"), (0, "B")]
    b = io.BytesIO(); Image.new("RGB", (90, 60), "red").save(b, "PNG")
    files = [("files", ("a.png", b.getvalue(), "image/png")), ("files", ("b.png", b.getvalue(), "image/png"))]
    r = client.post("/pdf", files=files, data={"width": "40", "height": "40", "max_total": "30", "cycle": "on"})
    assert r.headers["x-bilder"] == "30"
    r = client.post("/pdf", files=files, data={"width": "40", "height": "40", "names": ["Lian", "Lea"], "counts": ["3", "2"], "vpos": "below"})
    assert r.status_code == 200 and r.headers["x-bilder"] == "5"


def test_lock_confirmation_ui(client):
    t = client.get("/schreiben").text
    assert 'id="lockcode"' in t and "unumkehrbar" in t and "lockOk()" in t


def test_pdf_styles_and_preview(client):
    from PIL import Image
    import io
    b = io.BytesIO(); Image.new("RGB", (90, 60), "red").save(b, "PNG")
    files = [("files", ("a.png", b.getvalue(), "image/png"))]
    base = {"width": "40", "height": "50", "names": ["Lian Müller"], "counts": ["2"]}
    for extra in ({"rotation": "90", "hpos": "right"}, {"rotation": "180", "vpos": "top", "upper": "on"},
                  {"size_mode": "fixed", "size": "20", "bg": "none", "font": "Times-Bold"}, {"font": "ttf:gibtsnicht"}):
        r = client.post("/pdf", files=files, data={**base, **extra})
        assert r.status_code == 200 and r.headers["x-bilder"] == "2", extra
    r = client.post("/pdf/vorschau", files=files, data={**base, "preview_name": "Lian", "rotation": "270"})
    assert r.status_code == 200 and r.content.startswith(b"\x89PNG")
    r = client.post("/pdf/vorschau", data={"width": "40", "height": "40", "preview_name": "Beispielname"})
    assert r.status_code == 200
    assert "Schreibrichtung" in client.get("/pdf").text


def test_pdf_page_script_in_body(client):
    t = client.get("/pdf").text
    assert "<script" not in t.split("</title>")[0].split("<title>")[1]
    assert "function addRow" in t and t.index("function addRow") > t.index("usenames")
