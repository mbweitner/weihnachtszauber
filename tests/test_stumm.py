from datetime import datetime

from helpers import upload


def _setup(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    client.post("/einstellungen", data={"output": "server", "player_cmd": "sh -c 'sleep 5' x"})
    return t


def test_mute_switch(client):
    t = _setup(client)
    client.post("/stumm")
    page = client.get(f"/t/{t}").text
    assert "stumm" in page and "<audio" in page          # Ton läuft stattdessen am Handy
    assert client.get("/api/player").json()["status"] == "stopped"
    assert client.post(f"/t/{t}/server-abspielen").json()["ok"] is False
    assert "🔇" in client.get("/tags").text
    client.post("/stumm")
    assert "Lautsprecher" in client.get(f"/t/{t}").text and client.get("/api/player").json()["status"] == "playing"
    client.post("/api/player/stop")


def test_quiet_hours_logic():
    from app.common import in_quiet_hours, server_muted
    s = {"quiet_from": "22:00", "quiet_to": "07:00"}
    assert in_quiet_hours(s, datetime(2026, 12, 24, 23, 30)) and in_quiet_hours(s, datetime(2026, 12, 25, 6, 59))
    assert not in_quiet_hours(s, datetime(2026, 12, 25, 7, 0)) and not in_quiet_hours(s, datetime(2026, 12, 24, 12, 0))
    assert not in_quiet_hours({"quiet_from": "08:00", "quiet_to": "08:00"}) and not in_quiet_hours({})
    assert in_quiet_hours({"quiet_from": "08:00", "quiet_to": "18:00"}, datetime(2026, 1, 1, 9, 0))
    assert server_muted({"server_mute": "1"})
