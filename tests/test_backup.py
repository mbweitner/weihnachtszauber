import io
import zipfile

from helpers import upload


def test_backup_roundtrip(client):
    upload(client, ["Lian_zettel_1.mp3", "abschluss.mp3"], data=b"ID3-original")
    t = client.post("/api/tags", json={"sound_id": 1, "note": "wichtig"}).json()["token"]
    z = client.get("/sicherung.zip")
    assert z.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    assert "weihnachtszauber.db" in names and "audio/abschluss.mp3" in names
    # Daten verändern, dann Sicherung einspielen
    client.post(f"/api/tags/{t}/loeschen")
    client.post("/sounds/2/loeschen")
    assert client.get(f"/api/tags/{t}").status_code == 404
    r = client.post("/sicherung/import", files={"file": ("s.zip", z.content)}, data={"confirm": "1"}, follow_redirects=False)
    assert "msg=" in r.headers["location"]
    assert client.get(f"/api/tags/{t}").json()["note"] == "wichtig"
    assert client.get("/audio/2").content == b"ID3-original"
    assert "sicherung-vor-import" in client.get("/sicherung").text


def test_backup_rejects_bad_zip(client):
    r = client.post("/sicherung/import", files={"file": ("x.zip", b"kein zip")}, data={"confirm": "1"}, follow_redirects=False)
    assert "err=" in r.headers["location"]
    bad = io.BytesIO()
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("weihnachtszauber.db", b""); z.writestr("../evil.txt", "x")
    r = client.post("/sicherung/import", files={"file": ("x.zip", bad.getvalue())}, data={"confirm": "1"}, follow_redirects=False)
    assert "err=" in r.headers["location"]
    r = client.post("/sicherung/import", files={"file": ("x.zip", b"")}, data={}, follow_redirects=False)
    assert "Best" in r.headers["location"] or "err=" in r.headers["location"]
