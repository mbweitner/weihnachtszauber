#!/usr/bin/env python3
"""BLE-Brücke: verbindet sich mit dem Zauberstab und gibt gelesene Sticker an den Weihnachtszauber-Server weiter.

Ablauf: Stab liest NTAG-Sticker -> meldet den Inhalt per BLE (Notify) -> diese Brücke ruft
POST <Server>/api/zauberstab/scan auf -> Server spielt den Zettel. Das Ergebnis steht im Log der Brücke
(journalctl --user -u zauberstab-bruecke). Bei Verbindungsabbruch sucht die Brücke automatisch neu.

Aufruf:  python3 zauberstab_bruecke.py [--server http://127.0.0.1:8000] [--name Zauberstab] [--adresse AA:BB:..]
Umgebung: WZ_SERVER, WZ_ADMIN_PASSWORD (falls die Verwaltung per Passwort geschützt ist).
"""
import argparse
import asyncio
import base64
import json
import logging
import os
import ssl
import urllib.error
import urllib.request

SERVICE_UUID = "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
BATTERIE_UUID = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
SCAN_UUID = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"      # Stab -> PC (Notify): Inhalt des Stickers (UTF-8)

log = logging.getLogger("zauberstab")


def server_call(server, payload, password="", timeout=5):
    """Schickt den Sticker-Inhalt an den Server. Gibt das Ergebnis-Wörterbuch zurück (nie eine Ausnahme)."""
    return post_json(server, "/api/zauberstab/scan", {"payload": payload}, password, timeout)


def akku_mv(data):
    """Akkuspannung aus dem BLE-Wert (2 Byte, little endian, 0xFFFF = nicht gemessen); sonst None."""
    if data is None or len(data) < 2:
        return None
    v = int.from_bytes(bytes(data[:2]), "little")
    return None if v == 0xFFFF else v


def send_status(server, verbunden, mv, password="", call=None):
    """Meldet Verbindung und Akkustand an den Server (für die Seite /zauberstab)."""
    return (call or post_json)(server, "/api/zauberstab/status", {"verbunden": verbunden, "akku_mv": mv}, password)


def post_json(server, path, obj, password="", timeout=5):
    req = urllib.request.Request(server.rstrip("/") + path, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    if password:
        req.add_header("Authorization", "Basic " + base64.b64encode(f":{password}".encode()).decode())
    ctx = ssl._create_unverified_context() if server.startswith("https://127.") or server.startswith("https://localhost") else None
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:  # z. B. 400 bei fremdem Sticker
        try:
            return json.loads(e.read())
        except ValueError:
            return {"ok": False, "status": "fehler", "text": f"HTTP {e.code}"}
    except (OSError, ValueError) as e:
        return {"ok": False, "status": "fehler", "text": f"Server nicht erreichbar: {e}"}


def handle_scan(data, server, password="", call=server_call):
    """Verarbeitet eine Meldung des Stabs; gibt das Ergebnis des Servers zurück (Status ok/unbekannt/leer/gesperrt/stumm/fehler)."""
    payload = bytes(data).decode("utf-8", errors="replace").strip("\x00 \r\n")
    res = call(server, payload, password)
    log.info("Sticker %r -> %s (%s)", payload, res.get("status"), res.get("text"))
    return res.get("status", "fehler")


async def run(args):
    from bleak import BleakClient, BleakScanner  # erst hier, damit Tests ohne bleak laufen
    loop = asyncio.get_running_loop()
    while True:
        try:
            log.info("Suche Zauberstab …")
            dev = None
            if args.adresse:
                dev = await BleakScanner.find_device_by_address(args.adresse, timeout=10)
            else:
                dev = await BleakScanner.find_device_by_filter(
                    lambda d, ad: SERVICE_UUID in [u.lower() for u in (ad.service_uuids or [])] or d.name == args.name, timeout=10)
            if not dev:
                await loop.run_in_executor(None, send_status, args.server, False, None, args.passwort)
                continue
            gone = asyncio.Event()
            async with BleakClient(dev, disconnected_callback=lambda _c: loop.call_soon_threadsafe(gone.set)) as cl:
                log.info("Verbunden mit %s", dev.address)

                async def on_scan(_char, data):
                    await loop.run_in_executor(None, handle_scan, data, args.server, args.passwort)

                await cl.start_notify(SCAN_UUID, on_scan)
                state = {"mv": None}

                async def lese_akku():
                    try:
                        state["mv"] = akku_mv(await cl.read_gatt_char(BATTERIE_UUID))
                    except Exception:  # ältere Firmware ohne Akku-Wert
                        state["mv"] = None

                async def melden():
                    while not gone.is_set():
                        await lese_akku()
                        await loop.run_in_executor(None, send_status, args.server, True, state["mv"], args.passwort)
                        try:
                            await asyncio.wait_for(gone.wait(), 20)
                        except asyncio.TimeoutError:
                            pass

                meldung = asyncio.ensure_future(melden())
                await gone.wait()
                meldung.cancel()
            log.warning("Verbindung zum Zauberstab verloren.")
            await loop.run_in_executor(None, send_status, args.server, False, None, args.passwort)
        except Exception as e:
            log.warning("BLE-Fehler: %s", e)
        await asyncio.sleep(2)


def find_server():
    """Ohne Angabe: den lokalen Server suchen (HTTPS mit selbst erstelltem Zertifikat auf 8443, sonst HTTP auf 8000)."""
    for url in ("https://localhost:8443", "http://127.0.0.1:8000"):
        try:
            urllib.request.urlopen(url + "/", timeout=2, context=ssl._create_unverified_context() if url.startswith("https") else None)
        except urllib.error.HTTPError:
            return url  # der Server antwortet (auch mit Fehlerseite)
        except Exception:
            continue
        return url
    return "http://127.0.0.1:8000"


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--server", default=os.environ.get("WZ_SERVER", ""), help="Adresse des Servers (ohne Angabe wird der lokale Server gesucht)")
    p.add_argument("--name", default="Zauberstab")
    p.add_argument("--adresse", default=os.environ.get("WZ_STAB_ADRESSE", ""), help="BLE-Adresse des Stabs (optional)")
    p.add_argument("--passwort", default=os.environ.get("WZ_ADMIN_PASSWORD", ""))
    args = p.parse_args()
    args.server = args.server or find_server()
    print(f"Server: {args.server}", flush=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
