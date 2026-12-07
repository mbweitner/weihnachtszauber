# 🎄 Weihnachtszauber

Sprechende Geschenkaufkleber per NFC. Ein kleiner Webserver im Heimnetz ordnet NFC-Stickern (NTAG215) deine MP3-Sprachdateien zu. Antippen des Stickers öffnet `https://<server>/t/<token>`, dort liegt eine große Abspielfläche (oder der Ton kommt direkt aus dem Lautsprecher am PC). Deutsche Oberfläche, keine Cloud, keine Anmeldung.

## Installation (Ubuntu 24.04)

```bash
sudo apt install python3-venv mpv      # mpv oder ffmpeg (ffplay) für Wiedergabe am Server
git clone https://github.com/mbweitner/weihnachtszauber.git
cd weihnachtszauber
./start.sh                             # legt .venv an und startet auf Port 8000 (ohne HTTPS)
```
Daten (Datenbank + MP3s) liegen in `data/` (anderer Ort: Umgebungsvariable `WZ_DATA`). Tests: `.venv/bin/pytest`.

**Feste Adresse:** Gib dem PC im Router eine DHCP-Reservierung (feste IP). Die Adresse wird auf die Sticker geschrieben; ändert sie sich, müssen alle neu beschrieben werden. `.local`-Namen funktionieren auf Android nicht überall, also besser die IP.

## Ablauf

1. **Einstellungen** öffnen und die *Adresse des Servers* eintragen (z. B. `https://192.168.1.50:8443`).
2. **Sounds** → MP3s hochladen (mehrere auf einmal) oder einen Ordner auf dem PC importieren. Erkannt werden `NAME_zettel_X.mp3`, `begruessung*.mp3`, `abschluss*.mp3`; alles andere heißt „Sonstiges“.
3. **Sticker beschreiben** (am Android-Handy): Sound wählen *oder* automatisch auswählen lassen, Sticker ans Handy halten, aufkleben. Optional Notiz („Geschenk für Lian“).
4. **Sticker** zeigt alle Einträge mit Status (angelegt / geschrieben / zugeordnet / abgespielt), Zuordnung ändern, Statistik zurücksetzen, Testabspielen, löschen.
   Nachträglich zuordnen: iPhone-Sticker antippen (unbelegte Sticker zeigen sofort die Auswahl) oder am Android „Sticker scannen & zuordnen“.

### Zuordnungsmodi (aus dem tiptoi-Tool)
- **Reihe**: nächster noch nicht vergebener Sound in Reihenfolge (Name, Begrüßung, Zettel 01…, Abschluss)
- **Einmalig**: zufällig, jeder Sound nur einmal
- **Verteilt**: zufällig, aber seltenste zuerst (gleichmäßig)
- **Frei**: zufällig, Wiederholungen erlaubt

Filter nach Name und Art (Zettel/Begrüßung/Abschluss) möglich. „Alle ohne Sound automatisch belegen“ füllt unbelegte Sticker in einem Rutsch.

### Ausgabe
- **Handy**: Seite mit großer Abspielfläche (iOS blockiert Autoplay, daher ein Tipp nötig).
- **Server**: Ton läuft sofort beim Scannen am PC (mpv/ffplay). Umschaltbar global oder pro Gerät (Einstellungen).
- **Bluetooth-Lautsprecher** am PC: koppeln (`bluetoothctl` oder Ubuntu-Einstellungen) und als Standard-Ausgabe wählen. Am Handy: Lautsprecher mit dem Handy koppeln.

## HTTPS für Web-NFC-Schreiben (nur Android/Chrome)

Lesen/Abspielen geht auch über `http://`. Beschreiben im Browser braucht HTTPS. Mit **mkcert** (Zertifikat für die IP des PCs):

```bash
sudo apt install mkcert libnss3-tools
mkcert -install
mkdir -p certs && mkcert -cert-file certs/cert.pem -key-file certs/key.pem 192.168.1.50 localhost
./start.sh        # erkennt certs/ und startet auf Port 8443 mit HTTPS
```
Dann die CA auf das Android-Handy übertragen und installieren: Datei `$(mkcert -CAROOT)/rootCA.pem` aufs Handy, *Einstellungen → Sicherheit → Verschlüsselung & Anmeldedaten → Zertifikat installieren → CA-Zertifikat*. Danach `https://192.168.1.50:8443/neu` in Chrome öffnen. (Alternativ Caddy mit `tls internal` als Reverse Proxy; gleiche CA-Installation nötig.)
iPhones müssen die CA nicht kennen, wenn nur `http://` auf den Stickern steht; mit `https://` muss sie auch dort installiert und vertraut werden. **Empfehlung:** erst 2–3 Sticker mit beiden Geräten testen.

## Ohne Web NFC schreiben
Unter *Sticker* → **CSV für NFC Tools** laden (Token + URL). In der App „NFC Tools“ (Android/iOS) pro Sticker einen „Link/URL“-Eintrag mit der URL schreiben. Auch ein USB-Leser (z. B. ACR122U) geht.

## Schreibschutz
„Dauerhaft schreibschützen“ ist **unumkehrbar** und wird nur nach ausdrücklicher Bestätigung ausgeführt. Erst sperren, wenn alles getestet ist.

## Sicherheit
Es gibt keine Anmeldung; der Server gehört nur ins Heimnetz (nicht per Portfreigabe ins Internet stellen). Sticker enthalten nur einen Zufalls-Token, nicht die UID.

## Noch offen / Ideen
- Nutzung außerhalb des Heimnetzes: statischer Export der Seiten + MP3s (noch nicht gebaut).
- Druckbare Beschriftung (A4-PDF), niedrige Priorität.
