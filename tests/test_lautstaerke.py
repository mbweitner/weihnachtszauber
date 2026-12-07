import re
import shutil
import subprocess

import pytest

from helpers import upload

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg nicht installiert")


def tone(tmp_path, name, volume):
    f = tmp_path / name
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-af", f"volume={volume}", str(f)], check=True)
    return f.read_bytes()


def mean_db(path):
    r = subprocess.run(["ffmpeg", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    return float(re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr).group(1))


def test_normalize_on_import(client, tmp_path):
    from app.db import AUDIO_DIR, ORIGINAL_DIR
    leise, laut = tone(tmp_path, "a.mp3", 0.03), tone(tmp_path, "b.mp3", 0.9)
    files = [("files", ("Lian_zettel_1.mp3", leise, "audio/mpeg")), ("files", ("Lian_zettel_2.mp3", laut, "audio/mpeg"))]
    client.post("/sounds/import", files=files, data={"normalize": "on"})
    d1, d2 = mean_db(AUDIO_DIR / "Lian_zettel_1.mp3"), mean_db(AUDIO_DIR / "Lian_zettel_2.mp3")
    assert abs(d1 - d2) < 3, (d1, d2)  # vorher ca. 30 dB Unterschied
    assert (ORIGINAL_DIR / "Lian_zettel_1.mp3").read_bytes() == leise
    assert "angeglichen" in client.get("/sounds").text
    client.post("/sounds/originale")
    assert (AUDIO_DIR / "Lian_zettel_1.mp3").read_bytes() == leise


def test_normalize_all_later(client, tmp_path):
    from app.db import AUDIO_DIR
    leise = tone(tmp_path, "a.mp3", 0.03)
    upload(client, ["abschluss.mp3"], data=leise)
    before = mean_db(AUDIO_DIR / "abschluss.mp3")
    r = client.post("/sounds/angleichen", follow_redirects=False)
    assert "1+Sounds+angeglichen" in r.headers["location"]
    assert mean_db(AUDIO_DIR / "abschluss.mp3") > before + 10


def test_without_flag_untouched(client, tmp_path):
    from app.db import AUDIO_DIR
    data = tone(tmp_path, "a.mp3", 0.5)
    upload(client, ["abschluss.mp3"], data=data)
    assert (AUDIO_DIR / "abschluss.mp3").read_bytes() == data
