import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("bruecke", Path(__file__).parent.parent / "zauberstab/bruecke/zauberstab_bruecke.py")
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)


def test_handle_scan_result():
    seen = []

    def fake(server, payload, pw):
        seen.append((server, payload))
        return {"status": "gesperrt"}
    assert br.handle_scan(b"https://x/t/Abc\x00", "http://s", call=fake) == "gesperrt"
    assert seen == [("http://s", "https://x/t/Abc")]
    assert br.handle_scan(b"x", "http://s", call=lambda *a: {}) == "fehler"


def test_server_unreachable():
    assert br.server_call("http://127.0.0.1:1", "x", timeout=1)["status"] == "fehler"


def test_akku_und_status():
    import sys
    sys.path.insert(0, "zauberstab/bruecke")
    from zauberstab_bruecke import akku_mv, send_status
    assert akku_mv(bytes([0x6C, 0x0F])) == 3948
    assert akku_mv(bytes([0xFF, 0xFF])) is None and akku_mv(b"") is None and akku_mv(None) is None
    got = []
    send_status("http://x", True, 3900, "pw", call=lambda *a: got.append(a))
    assert got == [("http://x", "/api/zauberstab/status", {"verbunden": True, "akku_mv": 3900}, "pw")]
