import io
import sqlite3

from helpers import upload


def set_url(client, token, url):
    from app import db as database
    c = sqlite3.connect(database.DB_PATH)
    c.execute("UPDATE tags SET url=? WHERE token=?", (url, token)); c.commit(); c.close()


def test_url_wird_beim_anlegen_gespeichert(client):
    upload(client, ["Lian_zettel_1.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()
    a = client.get("/api/umziehen").json()
    assert a["total"] == 1 and a["groups"][0]["count"] == 1 and t["url"].startswith(a["groups"][0]["origin"])


def test_abweichende_adresse_wird_erkannt_und_uebernommen(client):
    upload(client, ["Lian_zettel_1.mp3", "Lea_zettel_2.mp3"])
    tokens = [client.post("/api/tags", json={"sound_id": i}).json()["token"] for i in (1, 2)]
    for t in tokens:
        set_url(client, t, "http://192.168.178.50:8000/t/" + t)
    a = client.get("/api/umziehen").json()
    assert a["problem"] and a["groups"][0]["origin"] == "http://192.168.178.50:8000" and a["groups"][0]["count"] == 2
    page = client.get("/umziehen").text
    assert "192.168.178.50" in page and "stimmt <b>nicht</b>" in page and "Statisch" in page
    client.post("/umziehen/adresse-uebernehmen", follow_redirects=False)
    from app import db as database
    with database.db() as c:
        assert database.get_settings(c)["base_url"] == "http://192.168.178.50:8000"
    # neue Sticker bekommen jetzt dieselbe Adresse wie die alten
    assert client.post("/api/tags", json={"sound_id": 1, "allow_duplicate": True}).json()["url"].startswith("http://192.168.178.50:8000/t/")


def test_umzug_per_sicherung_behaelt_token_und_adresse(client):
    upload(client, ["Lian_zettel_1.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    set_url(client, t, "http://10.0.0.5:8000/t/" + t)
    z = client.get("/sicherung.zip").content
    client.post(f"/api/tags/{t}/loeschen")
    client.post("/sicherung/import", files={"file": ("s.zip", z)}, data={"confirm": "1"})
    assert client.get(f"/api/tags/{t}").json()["bekannt"]
    assert client.get("/api/umziehen").json()["groups"][0]["origin"] == "http://10.0.0.5:8000"
