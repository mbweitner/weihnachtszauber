import time

from helpers import upload


def _setup(client, greet=True):
    upload(client, ["Lian_zettel_1.mp3", "Begruessung_Lian.mp3", "begruessung.mp3", "Lea_zettel_1.mp3"])
    ids = {s["label"]: s["id"] for s in client.get("/api/sounds").json()}
    client.post("/einstellungen", data={"output": "handy", **({"greet_first": "on"} if greet else {})})
    return ids


def test_greeting_first_time_only_handy(client):
    ids = _setup(client)
    t = client.post("/api/tags", json={"sound_id": ids["Lian – Zettel 01"]}).json()["token"]
    page = client.get(f"/t/{t}").text
    assert f"[{ids['Begrüßung Lian'] if 'Begrüßung Lian' in ids else ids['Lian – Begrüßung']}, {ids['Lian – Zettel 01']}]" in page.replace('\n', '')
    client.post(f"/t/{t}/gespielt", data={"via": "handy"})
    assert f"[{ids['Lian – Zettel 01']}]" in client.get(f"/t/{t}").text.replace('\n', '')  # nur noch der Zettel


def test_greeting_fallback_and_off(client):
    ids = _setup(client)
    t = client.post("/api/tags", json={"sound_id": ids["Lea – Zettel 01"]}).json()["token"]  # keine Lea-Begrüßung -> allgemeine
    gid = ids["Begrüßung"]
    assert f"[{gid}, {ids['Lea – Zettel 01']}]" in client.get(f"/t/{t}").text.replace('\n', '')
    client.post("/einstellungen", data={"output": "handy"})  # ausgeschaltet
    assert f"[{ids['Lea – Zettel 01']}]" in client.get(f"/t/{t}").text.replace('\n', '')


def test_server_queue_order(client, tmp_path):
    ids = _setup(client)
    log = tmp_path / "log.txt"
    client.post("/einstellungen", data={"output": "server", "greet_first": "on", "player_cmd": f"sh -c 'echo $1 >> {log}; sleep 0.2' x"})
    t = client.post("/api/tags", json={"sound_id": ids["Lian – Zettel 01"]}).json()["token"]
    client.get(f"/t/{t}")
    for _ in range(30):
        if log.exists() and len(log.read_text().split()) >= 2:
            break
        time.sleep(0.1)
    lines = [l.rsplit("/", 1)[-1] for l in log.read_text().split()]
    assert lines == ["Begruessung_Lian.mp3", "Lian_zettel_1.mp3"]
    client.post("/api/player/stop")
