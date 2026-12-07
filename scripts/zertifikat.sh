#!/usr/bin/env bash
# Erzeugt ein lokal vertrauenswürdiges HTTPS-Zertifikat (mkcert) für den Weihnachtszauber-Server.
# Aufruf: scripts/zertifikat.sh [IP-oder-Hostname ...]   (ohne Angabe: IP dieses PCs)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p certs

if ! command -v mkcert >/dev/null; then
  echo "mkcert fehlt – installiere über apt (sudo nötig) …"
  sudo apt-get update -qq && sudo apt-get install -y mkcert libnss3-tools \
    || { echo "apt-Installation fehlgeschlagen. Binary von https://github.com/FiloSottile/mkcert/releases laden, als 'mkcert' ins PATH legen und Skript neu starten."; exit 1; }
fi

# certutil (libnss3-tools) wird gebraucht, damit mkcert die CA auch in Chrome/Chromium/Firefox einträgt
command -v certutil >/dev/null || sudo apt-get install -y libnss3-tools

NAMES=("$@")
if [ ${#NAMES[@]} -eq 0 ]; then
  IP=$(hostname -I | awk '{print $1}')
  NAMES=("$IP" "$(hostname)" "$(hostname).local" localhost 127.0.0.1)
fi
echo "Zertifikat für: ${NAMES[*]}"

mkcert -install                       # eigene CA im System/Browser dieses PCs eintragen
mkcert -cert-file certs/cert.pem -key-file certs/key.pem "${NAMES[@]}"
cp "$(mkcert -CAROOT)/rootCA.pem" certs/rootCA.pem

cat <<M
BROWSER AM PC: Chrome/Firefox neu starten, damit sie die neue CA kennen. Und die Seite mit genau
  einer dieser Adressen öffnen: ${NAMES[*]} (andere Adressen/Namen lösen eine Warnung aus).
  Firefox als Snap oder Chromium als Snap sehen die CA oft nicht: in Firefox unter about:config
  security.enterprise_roots.enabled auf true setzen, oder certs/rootCA.pem unter
  Einstellungen → Datenschutz & Sicherheit → Zertifikate anzeigen → Zertifizierungsstellen → Importieren laden.

Fertig. Dateien in certs/ (cert.pem, key.pem, rootCA.pem).
1. Server starten:  ./start.sh   (HTTPS auf Port 8443)
2. CA aufs Handy bringen: https://${NAMES[0]}:8443/ca.crt im Handy-Browser öffnen
   (Warnung einmalig bestätigen) oder certs/rootCA.pem per Kabel/Mail/AirDrop senden.
3. CA installieren – siehe README, Abschnitt „HTTPS“.
   WICHTIG: Die rootCA.pem / rootCA-key.pem niemals weitergeben oder ins Internet stellen (Letzteres liegt in $(mkcert -CAROOT)).
M
