#!/usr/bin/env bash
# Macht die Abspielseiten des Weihnachtszaubers sicher öffentlich erreichbar (Ubuntu / Raspberry Pi OS).
#
#   scripts/oeffentlich.sh                      # Einrichtung mit Tailscale Funnel (kostenlos, feste Adresse)
#   scripts/oeffentlich.sh --tunnel cloudflare  # Einrichtung mit Cloudflare Tunnel (braucht eine eigene Domain)
#   scripts/oeffentlich.sh --pruefen https://…  # nur von außen prüfen, ob nur Abspielseiten offen sind
#   scripts/oeffentlich.sh --entfernen          # Dienste und Tunnel wieder abschalten
#
# Aufbau: Zwei getrennte Dienste auf demselben Datenordner.
#   weihnachtszauber-public  lauscht NUR auf 127.0.0.1:8100, kennt nur /t/<token> (Abspielen) – das geht ins Internet.
#   weihnachtszauber         die normale Verwaltung im Heimnetz (Port 8000/8443), NICHT im Tunnel.
set -euo pipefail

PORT_PUBLIC=8100
TUNNEL=tailscale
MODE=setup
CHECK_URL=""
cd "$(dirname "$0")/.."
REPO="$(pwd)"
RUN_USER="${SUDO_USER:-${USER:-$(id -un)}}"

while [ $# -gt 0 ]; do
  case "$1" in
    --tunnel) TUNNEL="${2:-}"; shift 2 ;;
    --pruefen) MODE=check; CHECK_URL="${2:-}"; shift 2 ;;
    --entfernen) MODE=remove; shift ;;
    -h|--help) sed -n 2,11p "$0"; exit 0 ;;
    *) echo "Unbekannte Option: $1"; exit 1 ;;
  esac
done

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
ask()  { local a; read -r -p "$1 [j/N] " a; [[ "$a" =~ ^[jJyY] ]]; }
fail() { echo "FEHLER: $*" >&2; exit 1; }

# ---------- Prüfen von außen ----------
check() {
  local base="${1%/}" ok=1 code
  [ -n "$base" ] || fail "Adresse fehlt: --pruefen https://dein-name.ts.net"
  say "Prüfe $base"
  for p in /tags /sounds /schreiben /statistik /export.csv /sicherung.zip /api/sounds /api/health /pdf /einstellungen /docs; do
    code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$base$p" || echo 000)
    if [ "$code" = 404 ]; then echo "  ok     $p  → 404 (gesperrt)"; else echo "  OFFEN! $p  → $code"; ok=0; fi
  done
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$base/t/gibtesnicht1234" || echo 000)
  [ "$code" = 404 ] && echo "  ok     /t/<unbekannt>  → 404" || { echo "  ?      /t/<unbekannt> → $code (erwartet 404)"; ok=0; }
  [ "$ok" = 1 ] && say "Alles zu bis auf die Abspielseiten." || { say "ACHTUNG: Das Ergebnis oben passt nicht. Tunnel nicht weitergeben!"; return 1; }
}

if [ "$MODE" = check ]; then check "$CHECK_URL"; exit $?; fi

if [ "$MODE" = remove ]; then
  say "Entferne Dienste"
  sudo systemctl disable --now weihnachtszauber-public weihnachtszauber 2>/dev/null || true
  sudo rm -f /etc/systemd/system/weihnachtszauber-public.service /etc/systemd/system/weihnachtszauber.service
  sudo systemctl daemon-reload
  command -v tailscale >/dev/null && sudo tailscale funnel reset || true
  echo "Fertig. (Cloudflare-Tunnel ggf. im Cloudflare-Dashboard und mit 'sudo cloudflared service uninstall' entfernen.)"
  exit 0
fi

# ---------- Einrichtung ----------
[ "$(id -u)" -ne 0 ] || fail "Bitte als normaler Benutzer starten (nicht mit sudo); das Skript fragt bei Bedarf selbst nach dem Passwort."
command -v systemctl >/dev/null || fail "systemd nicht gefunden."
case "$TUNNEL" in tailscale|cloudflare) ;; *) fail "--tunnel muss tailscale oder cloudflare sein";; esac

say "1/5  Python-Umgebung"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
mkdir -p "$REPO/data"

say "2/5  Tunnel"
URL=""
if [ "$TUNNEL" = tailscale ]; then
  if ! command -v tailscale >/dev/null; then
    echo "Tailscale ist nicht installiert. Der offizielle Installer (https://tailscale.com/install.sh) wird mit sudo ausgeführt."
    ask "Tailscale jetzt installieren?" || fail "Abgebrochen."
    curl -fsSL https://tailscale.com/install.sh | sh
  fi
  if ! tailscale status >/dev/null 2>&1; then
    echo "Gleich erscheint ein Anmelde-Link. Öffne ihn im Browser und melde dich bei Tailscale an (Konto ist kostenlos)."
    sudo tailscale up
  fi
  cat <<'TXT'

Funnel muss in deinem Tailscale-Konto erlaubt sein (einmalig, im Browser):
  https://login.tailscale.com/admin/dns   → „MagicDNS“ und „HTTPS Certificates“ aktivieren
  https://login.tailscale.com/admin/acls  → Funnel erlauben (der Befehl unten zeigt dir sonst einen Link dafür)
TXT
  ask "Weiter?" || fail "Abgebrochen."
  # Tunnel erst starten, wenn der Dienst läuft (Schritt 3), damit nichts ins Leere zeigt
else
  command -v cloudflared >/dev/null || fail "cloudflared fehlt. Installation: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/ – danach dieses Skript erneut starten."
  cat <<TXT

Im Cloudflare-Dashboard (Zero Trust → Networks → Tunnels) einen Tunnel anlegen und als „Public Hostname“
deine Adresse (z. B. zauber.deine-domain.de) mit Dienst  HTTP → localhost:$PORT_PUBLIC  eintragen.
Dort steht auch der Installationsbefehl mit dem Token (nur den langen Token danach hier einfügen).
TXT
  read -r -p "Adresse (z. B. https://zauber.deine-domain.de): " URL
  read -r -s -p "Tunnel-Token: " CFTOKEN; echo
  [ -n "$URL" ] && [ -n "$CFTOKEN" ] || fail "Adresse und Token nötig."
fi

say "3/5  Dienste einrichten"
ADMIN_ENV=/etc/weihnachtszauber.env
if [ ! -f "$ADMIN_ENV" ]; then
  umask 077
  tmp="$(mktemp)"
  echo "# Zusätzliche Einstellungen für den Verwaltungs-Dienst (WZ_ADMIN_PASSWORD = Passwortschutz)" > "$tmp"
  if ask "Verwaltung im Heimnetz zusätzlich mit Passwort schützen?"; then
    read -r -s -p "Passwort: " PW; echo
    [ -n "$PW" ] && echo "WZ_ADMIN_PASSWORD=$PW" >> "$tmp"
  fi
  sudo install -m 600 -o root -g root "$tmp" "$ADMIN_ENV"; rm -f "$tmp"
fi

sudo tee /etc/systemd/system/weihnachtszauber-public.service >/dev/null <<UNIT
[Unit]
Description=Weihnachtszauber (öffentlich, nur Abspielseiten)
After=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$REPO
Environment=WZ_MODE=public WZ_DATA=$REPO/data
ExecStart=$REPO/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port $PORT_PUBLIC --proxy-headers --forwarded-allow-ips=127.0.0.1 --no-server-header
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=$REPO/data
ProtectKernelTunables=true
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX

[Install]
WantedBy=multi-user.target
UNIT

sudo tee /etc/systemd/system/weihnachtszauber.service >/dev/null <<UNIT
[Unit]
Description=Weihnachtszauber (Verwaltung im Heimnetz)
After=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$REPO
EnvironmentFile=$ADMIN_ENV
ExecStart=$REPO/start.sh
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now weihnachtszauber-public weihnachtszauber
sleep 3
curl -fs "http://127.0.0.1:$PORT_PUBLIC/robots.txt" >/dev/null || fail "Öffentlicher Dienst antwortet nicht: journalctl -u weihnachtszauber-public -n 50"
[ "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT_PUBLIC/tags")" = 404 ] || fail "Öffentlicher Dienst sperrt /tags nicht – NICHT freigeben!"
echo "Öffentlicher Dienst läuft lokal und sperrt die Verwaltung."

say "4/5  Tunnel starten"
if [ "$TUNNEL" = tailscale ]; then
  sudo tailscale funnel --bg "$PORT_PUBLIC"
  DNS="$(tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))')"
  URL="https://$DNS"
else
  sudo cloudflared service install "$CFTOKEN"
fi

say "5/5  Adresse für die Sticker festlegen und von außen prüfen"
echo "$URL" > "$REPO/data/oeffentliche-adresse.txt"
sudo sed -i '/^WZ_PUBLIC_URL=/d' "$ADMIN_ENV"; echo "WZ_PUBLIC_URL=$URL" | sudo tee -a "$ADMIN_ENV" >/dev/null
sudo systemctl restart weihnachtszauber
sleep 3
check "$URL" || true

cat <<TXT

════════════════════════════════════════════════════════════
 Deine öffentliche Adresse:  $URL
════════════════════════════════════════════════════════════
 WICHTIG: Diese Adresse wird auf die Sticker geschrieben und lässt sich danach nicht mehr ändern,
 ohne alle Sticker neu zu beschreiben. Erst wenn du sie behalten willst, Sticker beschreiben!
 (Ist sie in den Einstellungen unter „Adresse des Servers“ schon vorbelegt, passt alles; sonst dort eintragen.)
 Verwaltung bleibt im Heimnetz: http://<IP-des-PCs>:8000 bzw. https://…:8443
 Der Laptop/Pi muss laufen, damit die Sticker funktionieren. Dienste starten beim Booten automatisch.
TXT
