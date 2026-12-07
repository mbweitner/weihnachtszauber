from helpers import upload


def test_packlist_groups_by_person(client):
    upload(client, ["Lian_zettel_1.mp3", "Lea_zettel_1.mp3", "abschluss.mp3"])
    client.post("/api/tags", json={"sound_id": 1, "gift": "Lego"})
    client.post("/api/tags", json={"sound_id": 2, "gift": "Buch", "note": "Schleife rot"})
    client.post("/api/tags", json={"sound_id": 3, "recipient": "Oma"})
    client.post("/api/tags", json={})
    t = client.get("/packliste").text
    assert "Lian <span" in t and "Lea <span" in t and "Oma <span" in t and "(ohne Empfänger)" in t
    assert "Lego" in t and "Schleife rot" in t and "Lian – Zettel 01" in t
    only = client.get("/packliste?name=Lea").text
    assert "Buch" in only and "Lego" not in only
    assert "pagebreak" in client.get("/packliste?seite=1").text
