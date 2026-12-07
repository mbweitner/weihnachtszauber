import sys

from fastapi.testclient import TestClient


def _client(tmp_path, monkeypatch, android, apk=None):
    monkeypatch.setenv("WZ_DATA", str(tmp_path))
    monkeypatch.setenv("WZ_ANDROID", "1" if android else "0")
    if apk:
        monkeypatch.setenv("WZ_APK", str(apk))
    for m in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[m]
    import app.main
    return TestClient(app.main.app)


def test_app_seite_ohne_apk(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch, False) as c:
        r = c.get("/app")
        assert r.status_code == 200 and "noch keine APK" in r.text
        assert c.get("/app/weihnachtszauber.apk").status_code == 404


def test_app_download(tmp_path, monkeypatch):
    apk = tmp_path / "x.apk"
    apk.write_bytes(b"PK\x03\x04test")
    with _client(tmp_path, monkeypatch, True, apk) as c:
        r = c.get("/app")
        assert "weihnachtszauber.apk" in r.text and "<svg" in r.text
        d = c.get("/app/weihnachtszauber.apk")
        assert d.content == apk.read_bytes() and d.headers["content-type"] == "application/vnd.android.package-archive"


def test_android_polyfill_und_ton_immer_handy(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch, True) as c:
        assert "nfc-android.js" in c.get("/verbinden").text
        assert "Am PC" not in c.get("/einstellungen").text
        assert c.get("/static/nfc-android.js").status_code == 200


def test_pc_ohne_polyfill(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch, False) as c:
        assert "nfc-android.js" not in c.get("/verbinden").text


def test_sticker_adresse_nicht_localhost(tmp_path, monkeypatch):
    """Über 127.0.0.1 aufgerufen (App-WebView) müssen Sticker die Netzwerk-Adresse bekommen."""
    with _client(tmp_path, monkeypatch, True) as c:
        r = c.post("/api/tags", json={"sound_id": None}, headers={"host": "127.0.0.1:8000"})
        url = (r.json() or {}).get("url", "")
        assert "127.0.0.1" not in url
