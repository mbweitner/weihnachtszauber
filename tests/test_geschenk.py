from helpers import upload


def test_gift_and_recipient(client):
    upload(client, ["Lian_zettel_1.mp3", "Lea_zettel_1.mp3"])
    ids = {s["label"]: s["id"] for s in client.get("/api/sounds").json()}
    d = client.post("/api/tags", json={"sound_id": ids["Lian – Zettel 01"], "gift": "Lego"}).json()
    info = client.get(f"/api/tags/{d['token']}").json()
    assert info["gift"] == "Lego" and info["recipient"] == "Lian"  # Empfänger aus Sound-Name
    t2 = client.post("/api/tags", json={"sound_id": ids["Lea – Zettel 01"], "recipient": "Oma", "gift": "Buch"}).json()["token"]
    assert client.get(f"/api/tags/{t2}").json()["recipient"] == "Oma"
    # nachträglich ändern; leere Felder (None) lassen Werte unverändert
    client.post(f"/api/tags/{t2}/sound", json={"sound_id": ids["Lea – Zettel 01"], "gift": "Spiel"})
    i = client.get(f"/api/tags/{t2}").json()
    assert i["gift"] == "Spiel" and i["recipient"] == "Oma"
    page = client.get("/tags").text
    assert "Spiel" in page and "für <b>Oma" in page
    csv = client.get("/export.csv").text
    assert "für wen;geschenk" in csv and "Lego" in csv


def test_migration_adds_columns(client, tmp_path):
    import sqlite3
    from app import db
    c = sqlite3.connect(db.DB_PATH)
    cols = {r[1] for r in c.execute("PRAGMA table_info(tags)")}
    assert {"gift", "recipient"} <= cols
