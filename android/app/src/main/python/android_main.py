"""Startet den Weihnachtszauber-Server (uvicorn) innerhalb der Android-App."""
import os
import sys

_server = None


def run(data_dir, port, apk_path):
    global _server
    os.environ["WZ_DATA"] = data_dir
    os.environ["WZ_ANDROID"] = "1"
    os.environ["WZ_PORT"] = str(port)
    os.environ["WZ_SCHEME"] = "http"
    if apk_path:
        os.environ["WZ_APK"] = apk_path
    import uvicorn
    from app.main import app
    cfg = uvicorn.Config(app, host="0.0.0.0", port=int(port), log_level="info", loop="asyncio", http="h11", ws="none", lifespan="on")
    _server = uvicorn.Server(cfg)
    _server.install_signal_handlers = lambda: None  # läuft nicht im Hauptthread
    _server.run()


def stop():
    if _server is not None:
        _server.should_exit = True
