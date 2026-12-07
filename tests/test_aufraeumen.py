from helpers import upload


def test_cleanup(client):
    from app.db import AUDIO_DIR
    upload(client, ["Lian_zettel_1.mp3"], data=b"gleich")
    upload(client, ["Lian_zettel_2.mp3"], data=b"gleich")       # gleicher Inhalt
    upload(client, ["Lea_zettel_1.mp3"], data=b"anders")
    (AUDIO_DIR / "verwaist.mp3").write_bytes(b"x")
    client.post("/api/tags", json={"sound_id": 1})
    t_empty = client.post("/api/tags", json={}).json()["token"]
    t_used = client.post("/api/tags", json={"sound_id": 3}).json()["token"]
    page = client.get("/aufraeumen").text
    assert "Gleicher Inhalt" in page and "verwaist.mp3" in page and t_empty in page
    r = client.post("/aufraeumen/loeschen", data={"sounds": ["1", "2", "3"], "tags": [t_empty, t_used], "files": ["verwaist.mp3", "../etc/passwd"]}, follow_redirects=False)
    assert "1+Sounds,+1+Sticker,+1+Dateien" in r.headers["location"]  # nur Sound 2, leerer Sticker, verwaiste Datei
    ids = [s["id"] for s in client.get("/api/sounds").json()]
    assert sorted(ids) == [1, 3]
    assert client.get(f"/api/tags/{t_used}").status_code == 200 and client.get(f"/api/tags/{t_empty}").status_code == 404
    assert not (AUDIO_DIR / "verwaist.mp3").exists() and not (AUDIO_DIR / "Lian_zettel_2.mp3").exists()
