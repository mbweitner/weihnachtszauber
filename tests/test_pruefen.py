from helpers import upload


def test_problems(client):
    upload(client, ["Lian_zettel_1.mp3", "Lian_zettel_3.mp3", "Lea_zettel_1.mp3"])
    ids = {s["label"]: s["id"] for s in client.get("/api/sounds").json()}
    a = ids["Lian – Zettel 01"]
    t1 = client.post("/api/tags", json={"sound_id": a}).json()["token"]
    client.post("/api/tags", json={"sound_id": a, "allow_duplicate": True})
    client.post("/api/tags", json={})  # ohne Sound
    client.post(f"/api/tags/{t1}/geschrieben", json={})
    t = client.get("/pruefen").text
    assert "Doppelt vergebene" in t and "Lian – Zettel 01" in t
    assert "Lian</b>: fehlt 2" in t              # Lücke
    assert "Lea – Zettel 01" in t                 # nicht vergeben
    assert "⚠ doppelt" in client.get("/tags").text
    assert "Hinweis" in client.get("/").text
    from app.features.pruefen import problems
    from app.db import db
    with db() as c:
        p = problems(c)
    assert len(p["dup"]) == 1 and len(p["no_sound"]) == 1 and len(p["unused"]) == 2


def test_clean_state_has_no_warning(client):
    upload(client, ["abschluss.mp3"])
    t = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    client.post(f"/api/tags/{t}/geschrieben", json={})
    assert "Hinweis" not in client.get("/").text
