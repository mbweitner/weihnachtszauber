import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("bruecke", Path(__file__).parent.parent / "zauberstab/bruecke/zauberstab_bruecke.py")
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)


def test_handle_scan_feedback():
    seen = []

    def fake(server, payload, pw):
        seen.append((server, payload))
        return {"status": "gesperrt"}
    assert br.handle_scan(b"https://x/t/Abc\x00", "http://s", call=fake) == bytes([3])
    assert seen == [("http://s", "https://x/t/Abc")]
    assert br.handle_scan(b"x", "http://s", call=lambda *a: {}) == bytes([5])


def test_server_unreachable():
    assert br.server_call("http://127.0.0.1:1", "x", timeout=1)["status"] == "fehler"
