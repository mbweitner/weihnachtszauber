from helpers import upload


def test_scan_log(client):
    upload(client, ["Lian_zettel_1.mp3", "Lea_zettel_1.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1, "gift": "Lego"}).json()["token"]
    t2 = client.post("/api/tags", json={"sound_id": 2}).json()["token"]
    assert "noch nie" in client.get("/protokoll").text
    client.get(f"/t/{t}")
    client.post(f"/t/{t}/gespielt", data={"via": "handy"})
    client.get("/t/unbekanntes")
    client.get(f"/t/{t2}?admin=1")  # Verwaltung zählt nicht
    page = client.get("/protokoll").text
    assert "geöffnet" in page and "gescannt" in page and "abgespielt (Handy)" in page and "unbekannter Sticker" in page
    assert page.count("noch nie") == 1  # t2 nicht geöffnet
    only = client.get(f"/protokoll?token={t}").text
    assert "unbekannter Sticker" not in only


def test_test_mode_not_logged(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    client.post("/testmodus", data={"on": "1"})
    client.get(f"/t/{t}")
    assert "Noch nichts protokolliert" in client.get("/protokoll").text
