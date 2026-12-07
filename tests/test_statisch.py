import io
import zipfile

from helpers import upload


def test_static_export(client):
    upload(client, ["Lian_zettel_1.mp3", "Begruessung_Lian.mp3", "Lea_zettel_1.mp3"], data=b"ID3geheim")
    ids = {s["label"]: s["id"] for s in client.get("/api/sounds").json()}
    t1 = client.post("/api/tags", json={"sound_id": ids["Lian – Zettel 01"]}).json()["token"]
    client.post("/api/tags", json={})  # ohne Sound -> nicht exportiert
    client.post(f"/api/tags/{t1}/sound", json={"sound_id": ids["Lian – Zettel 01"], "unlock_date": "2099-12-24"})
    client.post("/einstellungen", data={"output": "handy", "base_url": "https://weihnachten.example.org", "greet_first": "on"})
    r = client.get("/statisch.zip")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    assert f"t/{t1}/index.html" in names and "index.html" in names and "404.html" in names and "LIESMICH.txt" in names
    assert sum(n.startswith("t/") for n in names) == 1
    audio = [n for n in names if n.startswith("audio/")]
    assert len(audio) == 1 and not any("Lian" in n or "zettel" in n for n in audio)   # neutrale Namen, Begrüßung + Zettel
    page = z.read(f"t/{t1}/index.html").decode()
    assert "https://weihnachten.example.org/audio/" in page and "2099-12-24" in page and "wz_seen_" in page
    assert z.read("assets/style.css")
    assert "https://weihnachten.example.org" in z.read("LIESMICH.txt").decode()
    assert "Lian" not in page and "Statischer Export" in client.get("/statisch").text


def test_static_cli(client, tmp_path):
    import subprocess, sys, os
    upload(client, ["abschluss.mp3"])
    client.post("/api/tags", json={"sound_id": 1})
    out = subprocess.run([sys.executable, "-m", "app.features.statisch", str(tmp_path / "x.zip")], env={**os.environ, "WZ_DATA": os.environ["WZ_DATA"]},
                         capture_output=True, text=True)
    assert "1 Sticker-Seiten, 1 Audiodateien" in out.stdout, out.stderr
