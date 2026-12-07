#!/usr/bin/env bash
# Startet den Weihnachtszauber-Server. Mit certs/cert.pem + certs/key.pem läuft er per HTTPS (nötig zum Beschreiben per Web NFC).
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
if [ -f certs/cert.pem ] && [ -f certs/key.pem ]; then
  export WZ_SCHEME=https WZ_PORT="${PORT:-8443}"
  exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$WZ_PORT" --ssl-certfile certs/cert.pem --ssl-keyfile certs/key.pem
else
  echo "Hinweis: keine Zertifikate in certs/ – starte ohne HTTPS (Lesen geht, Web-NFC-Schreiben nicht)."
  export WZ_SCHEME=http WZ_PORT="${PORT:-8000}"
  exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$WZ_PORT"
fi
