from helpers import upload


def test_health_and_page(client):
    h = client.get("/api/health").json()
    assert h["sounds"] == 0 and h["written"] == 0 and h["base_ok"] is False and h["cert"] is False
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    client.post(f"/api/tags/{t}/geschrieben", json={})
    client.post("/einstellungen", data={"output": "handy", "base_url": "https://192.168.1.50:8443"})
    client.get(f"/t/{t}")
    h = client.get("/api/health").json()
    assert (h["sounds"], h["tags"], h["written"], h["scanned"]) == (1, 1, 1, 1) and h["base_ok"] and h["base_https"]
    page = client.get("/checkliste").text
    assert "Test-Checkliste" in page and "Zertifikat" in page and "iPhone" in page and 'data-id="write" data-auto="1" data-ok="1"' in page
