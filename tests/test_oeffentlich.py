import sys

import pytest
from fastapi.testclient import TestClient


def make_client(tmp_path, monkeypatch, **env):
    monkeypatch.setenv("WZ_DATA", str(tmp_path))
    for k in ("WZ_MODE", "WZ_ADMIN_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    for m in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[m]
    import app.main
    return TestClient(app.main.app, client=("203.0.113.5", 5000))


def seed(c):
    from app.db import AUDIO_DIR, db
    from app.common import import_audio
    with db() as k:
        import_audio(k, "Lian_zettel_1.mp3", b"ID3aaaa")
        import_audio(k, "Lea_zettel_2.mp3", b"ID3bbbb")
        k.execute("INSERT INTO tags(token,sound_id,no) VALUES('abc123',(SELECT id FROM sounds WHERE name='Lian'),1)")
        k.execute("INSERT INTO tags(token,sound_id,no) VALUES('leer99',NULL,2)")


@pytest.fixture()
def pub(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch, WZ_MODE="public") as c:
        seed(c)
        yield c


def test_public_allows_play_and_audio(pub):
    r = pub.get("/t/abc123")
    assert r.status_code == 200 and "/t/abc123/a/" in r.text
    assert r.headers["x-frame-options"] == "DENY" and r.headers["cache-control"] == "no-store"
    sid = int(r.text.split("/t/abc123/a/")[1].split('"')[0])
    a = pub.get(f"/t/abc123/a/{sid}")
    assert a.status_code == 200 and a.content == b"ID3aaaa"
    assert pub.post("/t/abc123/gespielt", data={"via": "server"}).status_code == 200


def test_public_audio_only_for_own_sound(pub):
    from app.db import db
    with db() as k:
        other = k.execute("SELECT id FROM sounds WHERE name='Lea'").fetchone()[0]
    assert pub.get(f"/t/abc123/a/{other}").status_code == 404
    assert pub.get("/audio/1").status_code == 404  # alte, durchzählbare Route ist öffentlich zu


def test_public_blocks_everything_else(pub):
    for path in ["/", "/tags", "/sounds", "/schreiben", "/statistik", "/export.csv", "/sicherung.zip", "/api/tags/abc123",
                 "/api/sounds", "/api/health", "/docs", "/openapi.json", "/pdf", "/einstellungen", "/statisch.zip", "/ca.crt"]:
        assert pub.get(path).status_code == 404, path
    for path in ["/api/tags", "/tags/abc123/reset", "/api/tags/abc123/loeschen", "/sounds/import", "/testmodus", "/t/abc123/server-abspielen"]:
        assert pub.post(path, json={}).status_code == 404, path


def test_public_ignores_admin_param_and_hides_sounds(pub):
    r = pub.get("/t/abc123?admin=1")
    assert "Lea" not in r.text and "zuordnen" not in r.text
    r = pub.get("/t/leer99")
    assert r.status_code == 200 and "zuordnen" not in r.text and "Lian" not in r.text


def test_public_rate_limit_for_guessing(pub):
    codes = [pub.get(f"/t/falsch{i}").status_code for i in range(12)]
    assert codes[:10] == [404] * 10 and 429 in codes[10:]
    assert pub.get("/t/abc123").status_code == 429  # auch gültige Tokens dieser IP warten kurz


def test_public_robots(pub):
    assert "Disallow: /" in pub.get("/robots.txt").text


def test_admin_password(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch, WZ_ADMIN_PASSWORD="geheim") as c:
        seed(c)
        assert c.get("/tags").status_code == 401
        assert c.get("/t/abc123").status_code == 200  # Abspielseite bleibt offen
        assert c.get("/t/abc123?admin=1").status_code == 401
        assert c.get("/tags", auth=("x", "falsch")).status_code == 401
        assert c.get("/tags", auth=("x", "geheim")).status_code == 200


def test_normal_mode_tokens_long(client):
    r = client.post("/api/tags", json={})
    assert len(r.json()["token"]) >= 16
