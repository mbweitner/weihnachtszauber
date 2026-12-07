from datetime import date, timedelta

from helpers import upload


def _tag(client):
    upload(client, ["abschluss.mp3"])
    return client.post("/api/tags", json={"sound_id": 1}).json()["token"]


def test_locked_until_date(client):
    t = _tag(client)
    future = (date.today() + timedelta(days=5)).isoformat()
    assert client.post(f"/api/tags/{t}/sound", json={"sound_id": 1, "unlock_date": future}).status_code == 200
    page = client.get(f"/t/{t}").text
    assert "Geduld" in page and "noch 5 Tage" in page and "<audio" not in page
    assert client.post(f"/t/{t}/gespielt", data={"via": "handy"}).status_code == 403
    assert client.post(f"/t/{t}/server-abspielen").status_code == 403
    assert "<audio" in client.get(f"/t/{t}?admin=1").text  # Verwaltung ignoriert die Sperre
    past = (date.today() - timedelta(days=1)).isoformat()
    client.post(f"/api/tags/{t}/sound", json={"sound_id": 1, "unlock_date": past})
    assert "<audio" in client.get(f"/t/{t}").text
    assert client.post(f"/api/tags/{t}/sound", json={"sound_id": 1, "unlock_date": "morgen"}).status_code == 400


def test_global_and_bulk(client):
    t = _tag(client)
    future = (date.today() + timedelta(days=2)).isoformat()
    client.post("/einstellungen", data={"output": "handy", "unlock_global": future})
    assert "Geduld" in client.get(f"/t/{t}").text
    client.post(f"/api/tags/{t}/sound", json={"sound_id": 1, "unlock_date": (date.today() - timedelta(days=1)).isoformat()})
    assert "<audio" in client.get(f"/t/{t}").text  # eigenes Datum geht vor
    client.post("/tags/freigabe-alle", data={"date": future})
    assert client.get(f"/api/tags/{t}").json()["unlock_date"] == future
    client.post("/tags/freigabe-alle", data={"clear": "1"})
    assert client.get(f"/api/tags/{t}").json()["unlock_date"] is None
