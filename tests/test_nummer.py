import io

from PIL import Image

from helpers import upload


def test_numbers_assigned_and_in_csv(client):
    upload(client, ["Lian_zettel_1.mp3", "Lian_zettel_2.mp3"])
    t1 = client.post("/api/tags", json={"sound_id": 1}).json()["token"]
    t2 = client.post("/api/tags", json={"sound_id": 2}).json()["token"]
    assert (client.get(f"/api/tags/{t1}").json()["no"], client.get(f"/api/tags/{t2}").json()["no"]) == (1, 2)
    client.post(f"/api/tags/{t1}/loeschen")
    t3 = client.post("/api/tags", json={}).json()["token"]
    assert client.get(f"/api/tags/{t3}").json()["no"] == 3
    assert "Nr. 3" in client.get("/tags").text and client.get("/export.csv").text.startswith("﻿nr;token")
    assert 'value="4"' in client.get("/pdf").text  # nächster freier Startwert


def test_migration_numbers_existing_tags(tmp_path):
    import sqlite3
    import subprocess, sys, os
    db = tmp_path / "weihnachtszauber.db"
    c = sqlite3.connect(db)
    c.executescript("CREATE TABLE tags(token TEXT PRIMARY KEY, sound_id INTEGER, note TEXT DEFAULT '', created TEXT DEFAULT CURRENT_TIMESTAMP, written_at TEXT, locked INTEGER DEFAULT 0);"
                    "INSERT INTO tags(token) VALUES('a'),('b'),('c');")
    c.commit(); c.close()
    code = "from app import db; db.init(); import sqlite3; print([r[0] for r in sqlite3.connect(db.DB_PATH).execute('select no from tags order by no')])"
    out = subprocess.run([sys.executable, "-c", code], env={**os.environ, "WZ_DATA": str(tmp_path)}, capture_output=True, text=True)
    assert "[1, 2, 3]" in out.stdout, out.stderr


def test_pdf_with_numbers(client):
    b = io.BytesIO(); Image.new("RGB", (90, 60), "red").save(b, "PNG")
    files = [("files", ("a.png", b.getvalue(), "image/png"))]
    for pos in ("tl", "tr", "bl", "br"):
        r = client.post("/pdf", files=files, data={"width": "40", "height": "40", "repeat": "12", "num_on": "on", "num_start": "98", "num_pos": pos})
        assert r.status_code == 200 and r.headers["x-bilder"] == "12"
    r = client.post("/pdf/vorschau", files=files, data={"width": "40", "height": "40", "num_on": "on", "num_start": "7"})
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"
