import os
import sys

import pytest
from fastapi.testclient import TestClient

os.environ["WZ_NO_BROADCAST"] = "1"  # Tests öffnen keine UDP-Sockets


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Frische App mit leerem Datenordner pro Test."""
    monkeypatch.setenv("WZ_DATA", str(tmp_path))
    for m in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[m]
    import app.main
    with TestClient(app.main.app) as c:
        yield c
