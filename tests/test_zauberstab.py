from helpers import upload


def _setup(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    client.post("/einstellungen", data={"output": "server", "player_cmd": "sh -c 'sleep 5' x"})
    return t


def test_extract_token():
    from app.features.zauberstab import extract_token
    assert extract_token("https://pc.ts.net/t/AbC123") == "AbC123"
    assert extract_token("http://192.168.1.5:8000/t/AbC123?admin=1") == "AbC123"
    assert extract_token("AbC123") == "AbC123"
    assert extract_token("https://example.com/") is None
    assert extract_token("") is None


def test_scan_plays_on_server(client):
    t = _setup(client)
    r = client.post("/api/zauberstab/scan", json={"payload": f"https://x.example/t/{t}"})
    assert r.json()["status"] == "ok"
    assert client.get("/api/player").json()["status"] == "playing"
    client.post("/api/player/stop")


def test_scan_results(client):
    t = _setup(client)
    assert client.post("/api/zauberstab/scan", json={"payload": "/t/nichtda"}).json()["status"] == "unbekannt"
    assert client.post("/api/zauberstab/scan", json={"payload": "https://x.de/"}).status_code == 400
    client.post("/stumm")
    assert client.post("/api/zauberstab/scan", json={"payload": t}).json()["status"] == "stumm"
    empty = client.post("/api/tags", json={}).json()["token"]
    assert client.post("/api/zauberstab/scan", json={"payload": empty}).json()["status"] == "leer"


def test_not_available_publicly(client, monkeypatch):
    import app.security as sec
    monkeypatch.setattr(sec, "PUBLIC", True)
    assert not sec._allowed("POST", "/api/zauberstab/scan")


def test_uid_payload_wird_erklaert(client):
    r = client.post("/api/zauberstab/scan", json={"payload": "UID:04A1B2C3D4E5F6"})
    assert r.json()["status"] == "uid" and "04A1B2C3D4E5F6" in r.json()["text"]
