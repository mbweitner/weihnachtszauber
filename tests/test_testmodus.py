from datetime import date, timedelta

from helpers import upload


def test_testmode_does_not_count_and_ignores_lock(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    future = (date.today() + timedelta(days=3)).isoformat()
    client.post(f"/api/tags/{t}/sound", json={"sound_id": 1, "unlock_date": future})
    client.post("/testmodus", data={"on": "1"})
    assert "Testmodus" in client.get("/tags").text
    assert "<audio" in client.get(f"/t/{t}").text  # Sperre ignoriert
    assert client.post(f"/t/{t}/gespielt", data={"via": "handy"}).json()["ok"]
    assert client.get(f"/api/tags/{t}").json()["plays"] == 0
    assert client.get(f"/api/tags/{t}").json()["status"] != "abgespielt"
    client.post("/testmodus", data={"on": "0"})
    assert "Testmodus:" not in client.get("/tags").text
    assert "Geduld" in client.get(f"/t/{t}").text
    client.post(f"/api/tags/{t}/sound", json={"sound_id": 1, "unlock_date": ""})
    client.post(f"/t/{t}/gespielt", data={"via": "handy"})
    assert client.get(f"/api/tags/{t}").json()["plays"] == 1


def test_testmode_server_play_not_counted(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    client.post("/einstellungen", data={"output": "server", "player_cmd": "sh -c 'sleep 5' x"})
    client.post("/testmodus", data={"on": "1"})
    client.get(f"/t/{t}")
    assert client.get(f"/api/tags/{t}").json()["plays"] == 0
    client.post("/api/player/stop")
