#!/usr/bin/env bash
# Startet Server UND Zauberstab-Brücke mit einem Befehl und zeigt die richtigen Adressen an.
# Strg+C beendet beide. Mit --verknuepfung wird einmalig eine Ubuntu-Verknüpfung (Startmenü + Schreibtisch) angelegt.
cd "$(dirname "$0")"
DIR="$(pwd)"

if [ "$1" = "--verknuepfung" ]; then
  mkdir -p "$HOME/.local/share/applications"
  F="$HOME/.local/share/applications/weihnachtszauber.desktop"
  cat > "$F" <<EOF
[Desktop Entry]
Type=Application
Name=Weihnachtszauber starten
Comment=Server und Zauberstab-Brücke starten
Exec=bash -c '"$DIR/start-zauberstab.sh"; echo; read -p "Beendet. Enter zum Schließen"'
Path=$DIR
Terminal=true
Icon=applications-games
Categories=Utility;
EOF
  chmod +x "$F"
  DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
  if [ -d "$DESK" ]; then
    cp "$F" "$DESK/Weihnachtszauber.desktop" && chmod +x "$DESK/Weihnachtszauber.desktop"
    gio set "$DESK/Weihnachtszauber.desktop" metadata::trusted true 2>/dev/null
    echo "Verknüpfung angelegt: Startmenü („Weihnachtszauber starten“) und $DESK/Weihnachtszauber.desktop"
    echo "Falls sie auf dem Schreibtisch grau ist: Rechtsklick → „Start erlauben“."
  else
    echo "Verknüpfung im Startmenü angelegt („Weihnachtszauber starten“)."
  fi
  exit 0
fi

if [ -f certs/cert.pem ] && [ -f certs/key.pem ]; then SCHEME=https; PORT="${PORT:-8443}"; else SCHEME=http; PORT="${PORT:-8000}"; fi
IP=$(python3 - <<'PY'
import socket
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("10.255.255.255", 1)); print(s.getsockname()[0])
except OSError:
    print("localhost")
PY
)
LOG="$DIR/server.log"
PIDS=()
stop() { trap - INT TERM EXIT; echo; echo "Beende Brücke und Server …"; kill "${PIDS[@]}" 2>/dev/null; wait 2>/dev/null; exit 0; }
trap stop INT TERM EXIT

echo "Starte Server …"
PORT="$PORT" ./start.sh > "$LOG" 2>&1 &
PIDS+=($!)
for i in $(seq 1 60); do
  (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null && break
  kill -0 "${PIDS[0]}" 2>/dev/null || { echo "Der Server ist nicht gestartet. Letzte Zeilen von $LOG:"; tail -n 15 "$LOG"; exit 1; }
  sleep 1
done

cat <<EOF

🎄 Weihnachtszauber läuft
   Verwaltung (PC):     $SCHEME://localhost:$PORT
   Handy / Sticker:     $SCHEME://$IP:$PORT
   Zauberstab-Status:   $SCHEME://localhost:$PORT/zauberstab
   Server-Meldungen:    $LOG
   Beenden:             Strg+C (stoppt Server und Brücke)

EOF

WZ_SERVER="$SCHEME://localhost:$PORT" zauberstab/bruecke/run.sh &
PIDS+=($!)
wait -n
echo "Ein Programm wurde beendet."
