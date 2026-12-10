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

## Öffentlich erreichbar (außerhalb des Heimnetzes)
`scripts/oeffentlich.sh` richtet einen kostenlosen Tunnel ein (Tailscale Funnel), der nur die Abspielseiten ins Internet lässt. Anleitung und Sicherheitsüberblick: [docs/oeffentlich.md](docs/oeffentlich.md). **Die Adresse steht fest auf den Stickern; erst einrichten, dann beschreiben.**

## Ablauf

1. **Einstellungen** (⚙): die *Adresse des Servers* eintragen, z. B. `https://192.168.1.50:8443`.
2. **Sounds**: MP3s importieren (mehrere auf einmal oder ganzer Ordner). Erkannt werden `NAME_zettel_X.mp3`, `begruessung*.mp3`, `abschluss*.mp3`. Dort filtern (Suche, Name, Art, Zettelnummer, „noch nicht vergeben“) und per Haken mehrere Sounds auswählen („Alle sichtbaren wählen“ geht auch). Die Auswahl bleibt gespeichert.
3. **Schreiben** (Android/Chrome/HTTPS): Reihenfolge prüfen (↑ ↓ ✕), dann „Los“. Der Reihe nach erscheint „Sticker 3 von 12: Lian – Zettel 07“, Sticker ans Handy halten, aufkleben, weiter. Alternativ „Bereits beschriebene Sticker neu zuordnen“ (Sticker scannen, nächster Sound der Auswahl wird zugeordnet) oder „Nur anlegen“ für den CSV-Weg.
4. **Sticker**: Liste mit Status, Sound ändern, Notiz, Testabspielen, löschen. Auch per iPhone: Sticker antippen, unbelegte Sticker zeigen sofort die Sound-Auswahl.
5. **Statistik**: Sticker und belegte Sounds pro Name, Vergabe je Sound, Vergabe je Zettelnummer.

**Keine Zufallsfunktionen:** jeder Sticker bekommt genau den Sound, den du gewählt hast. Ein Sound wird standardmäßig nur **einmal** vergeben; bereits vergebene werden beim Schreiben übersprungen. Mehrfachvergabe geht nur, wenn du „Mehrfachvergabe erlauben“ ausdrücklich ankreuzt (bei Änderungen im Sticker-Tab kommt eine Rückfrage).

### Sticker prüfen & zurücksetzen
Im Tab **Schreiben** gibt es oben den Reiter „Sticker prüfen & zurücksetzen“ (Android/Chrome/HTTPS). Er zeigt UID, vermuteten Chip-Typ, NDEF-Einträge (Typ, Inhalt, Größe) und, falls es ein Weihnachtszauber-Sticker ist, Sound, Notiz, Status und Wiedergaben aus der Datenbank. **Grenzen von Web NFC:** Chip-Typ (213/215/216), Gesamtspeicher und Schreibschutz-Status kann der Browser nicht auslesen; das steht auch so in der Anzeige. „Zurücksetzen“ schreibt eine leere NDEF-Nachricht (formatiert auch unbeschriebene Sticker) und löscht auf Wunsch den Datenbank-Eintrag. Dauerhaft gesperrte Sticker lassen sich nicht zurücksetzen; dann kommt eine entsprechende Meldung.

### Bilder-PDF (Tab „PDF“)
Bilder auswählen, Größe in mm (zuschneiden oder ganz zeigen), Wiederholungen je Bild **oder** maximale Gesamtzahl (auf Wunsch wiederholt sich die Auswahl zyklisch, bis die Maximalzahl erreicht ist), gruppiert oder abwechselnd, optional **Namen aufdrucken** (je Person Name + Anzahl; Schriftart inkl. der Schriften des PCs, Größe automatisch oder fest, Position oben/Mitte/unten oder unter dem Bild, Ausrichtung, Schreibrichtung waagerecht/senkrecht/kopfüber, Farben, Hintergrundband, Großbuchstaben) mit **Live-Vorschau** (abschaltbar), Rand/Abstand, Hoch-/Querformat, optional Dateiname als Beschriftung und Rahmen. Es werden so viele Bilder wie möglich pro A4-Seite angeordnet, weitere Seiten folgen automatisch.

### Ausgabe
- **Handy**: Seite mit großer Abspielfläche (iOS blockiert Autoplay, daher ein Tipp nötig).
- **PC**: Ton läuft sofort beim Scannen am PC (mpv/ffplay). Auf der Abspielseite und (als gelbe Leiste oben) in der Verwaltung gibt es **Pause/Weiter** und **Stopp**, auch beim Testabspielen (🔊). Ein neuer Scan ersetzt den laufenden Titel. Pause läuft bei mpv über dessen IPC-Socket, sonst über SIGSTOP/SIGCONT.
- Auf dem **Handy** hat die Abspielseite ebenfalls Pause/Weiter und Stopp. Umschaltbar global oder pro Gerät (Einstellungen).
- **Bluetooth-Lautsprecher** am PC: koppeln (`bluetoothctl` oder Ubuntu-Einstellungen) und als Standard-Ausgabe wählen.

## Server finden: QR-Code
Beim Start zeigt der Server in der Konsole seine Adresse als Text **und QR-Code**. Dieselbe Seite gibt es im Browser unter 📶 (`/verbinden`), mit QR-Code für Adresse und – bei HTTPS – für das CA-Zertifikat. Handy und PC müssen im selben WLAN sein (kein Gastnetz). Blockiert die Firewall, hilft `sudo ufw allow 8000/tcp` (bzw. 8443).

## HTTPS-Zertifikat (nötig für Web-NFC-Schreiben)

Lesen/Abspielen geht auch über `http://`; Schreiben im Browser braucht HTTPS. Ein Skript macht das lokal vertrauenswürdig:

```bash
scripts/zertifikat.sh            # nimmt die IP des PCs; oder: scripts/zertifikat.sh 192.168.1.50
./start.sh                       # erkennt certs/ und startet HTTPS auf Port 8443
```
Das Skript installiert `libnss3-tools` (damit die CA auch in Chrome und Firefox am PC landet) und bei Bedarf `mkcert`, legt eine lokale Zertifizierungsstelle (CA) an und erzeugt `certs/cert.pem`, `certs/key.pem` und `certs/rootCA.pem`. Damit das Handy dem Zertifikat traut, muss die CA dort installiert werden (die Server-IP muss fest sein, sonst Zertifikat neu erzeugen):

**Warnung „Nicht sicher“ am PC:** Ohne Zertifikat (Start über `http://`) zeigt Chrome immer „Nicht sicher“, das ist normal und harmlos im Heimnetz. Mit Zertifikat darf **keine** Warnung kommen. Kommt sie trotzdem: (1) Browser nach dem Skript komplett neu starten; (2) genau die Adresse nutzen, für die das Zertifikat erzeugt wurde (die IP aus der Konsole, nicht einen anderen Namen); (3) bei Firefox/Chromium als **Snap** (Ubuntu-Standard) die CA von Hand eintragen: Firefox → `about:config` → `security.enterprise_roots.enabled` = `true`, oder *Einstellungen → Datenschutz & Sicherheit → Zertifikate anzeigen → Zertifizierungsstellen → Importieren* mit `certs/rootCA.pem`; (4) Skript erneut ausführen, wenn sich die IP geändert hat.

**Android:** `https://<IP>:8443/ca.crt` im Handy-Browser öffnen (Warnung einmalig bestätigen) oder `rootCA.pem` aufs Handy kopieren. Dann *Einstellungen → Sicherheit (und Datenschutz) → Weitere Sicherheitseinstellungen → Verschlüsselung & Anmeldedaten → Zertifikat installieren → CA-Zertifikat* und die Datei wählen. Chrome neu starten.

**iPhone** (nur nötig, wenn auf den Stickern `https://` steht): `ca.crt` in Safari öffnen oder per AirDrop senden, „Profil geladen“ → *Einstellungen → Allgemein → VPN & Geräteverwaltung → Profil installieren*. Danach *Einstellungen → Allgemein → Info → Zertifikatsvertrauenseinstellungen* und die mkcert-CA **aktivieren**.

Die Datei `rootCAkey.pem` im Ordner `mkcert -CAROOT` ist geheim und darf den PC nie verlassen.

## Ohne Web NFC schreiben
Unter *Sticker* → **CSV für NFC Tools** laden (Token + URL). In der App „NFC Tools“ (Android/iOS) pro Sticker einen „Link/URL“-Eintrag mit der URL schreiben. Auch ein USB-Leser (z. B. ACR122U) geht.

## Schreibschutz
Der Schalter erscheint beim Schreiben mit deutlichem Warntext und lässt „Los“ erst zu, wenn ein zufälliger 4-stelliger Code korrekt eingetippt wurde.
„Dauerhaft schreibschützen“ ist **unumkehrbar** und wird nur nach ausdrücklicher Bestätigung ausgeführt. Erst sperren, wenn alles getestet ist.

## Sicherheit
Es gibt keine Anmeldung; der Server gehört nur ins Heimnetz (nicht per Portfreigabe ins Internet stellen). Sticker enthalten nur einen Zufalls-Token, nicht die UID.

## Noch offen / Ideen
- Nutzung außerhalb des Heimnetzes: statischer Export der Seiten + MP3s (noch nicht gebaut).
- Druckbare Beschriftung (A4-PDF), niedrige Priorität.

## Weitere Funktionen

- **Datensicherung** (Startseite → Datensicherung, `/sicherung`): ZIP-Export von Datenbank und Sounds, Import ersetzt alle Daten (vorher wird automatisch eine Kopie `data/sicherung-vor-import-*.zip` angelegt). Wichtig, weil die Token auf den Stickern fest sind.
- **Geschenk-Notiz:** Pro Sticker „Für wen“ (Standard: Name aus dem Sound), „Geschenk“ und „Notiz“. Beim Schreiben kann je Sound ein Geschenk eingetragen werden; in der Sticker-Liste, Suche, CSV und Sticker-Prüfung sichtbar.
- **Abspiel-Sperre:** Ein Sticker spielt erst ab einem Datum (z. B. 24.12.), davor sehen Beschenkte „Noch ein bisschen Geduld“ mit Resttagen. Datum pro Sticker (Tab „Sticker“), für alle auf einmal („Spielt erst ab“) oder als globaler Standard in den Einstellungen. Die Verwaltung (▶ Öffnen) ignoriert die Sperre.
- **Testmodus:** Einstellungen → Testmodus (oder Banner „Beenden“). Abspielen wird nicht gezählt, Sticker bleiben „ungespielt“, Abspiel-Sperren sind aus. Zum Ausprobieren vor dem Verschenken; danach beenden.
- **Begrüßung vor dem Zettel:** Einstellung „Beim ersten Abspielen zuerst die Begrüßung“. Beim ersten Scan spielt zuerst die Begrüßung zum selben Namen (sonst die allgemeine Begrüßung), danach der Zettel; ab dem zweiten Mal nur noch der Zettel. Funktioniert am Handy und am PC-Lautsprecher (mehrere Dateien hintereinander).
- **Prüfen** (`/pruefen`): doppelt vergebene Sounds (mit den betroffenen Stickern), Sticker ohne Sound, nicht geschriebene Sticker, nirgends vergebene Sounds, fehlende Audiodateien und Lücken in den Zettelnummern. Die Startseite zeigt bei Problemen einen Hinweis, in der Sticker-Liste steht „⚠ doppelt“.
- **Scan-Protokoll** (`/protokoll`): jedes Öffnen einer Sticker-Seite und jedes Abspielen mit Uhrzeit, dazu die Übersicht „Schon geöffnet?“ je Geschenk (erster Scan, Anzahl) und „noch nie“. Testmodus und Verwaltung schreiben nichts hinein.
- **Sticker-Nummer:** Jeder Sticker bekommt eine laufende Nummer („Nr. 7“ in der Sticker-Liste, in CSV und Packliste). Im Tab „PDF“ lässt sich optional eine fortlaufende Nummer als rundes Schild in einer Bildecke aufdrucken, der Startwert ist die nächste freie Sticker-Nummer. So tragen Bild und Sticker dieselbe Nummer.
- **Packliste** (`/packliste`): pro Person alle Geschenke mit Sticker-Nr., Zettel, Notiz und Abhak-Kästchen, druckoptimiert (optional eine Person pro Seite; „Als PDF speichern“ im Druckdialog).
- **Aufräumen** (`/aufraeumen`): doppelte Dateien (gleicher Inhalt), nicht vergebene Sounds, Sticker ohne Sound und verwaiste Audiodateien auf einen Blick, gezieltes Löschen mit Bestätigung. Gelöscht wird nur, was nirgends verwendet wird.
- **Lautstärke angleichen:** Beim Import (Haken „Lautstärke angleichen“) oder nachträglich für alle vorhandenen Sounds (Tab „Sounds“). Nutzt `ffmpeg` mit `loudnorm` (−16 LUFS), damit kein Zettel viel lauter ist. Die Originale liegen in `data/audio_original/` und lassen sich wiederherstellen. Installation: `sudo apt install ffmpeg`.
- **Stumm-Schalter:** Das 🔊/🔇 oben rechts schaltet den Lautsprecher am PC stumm (stoppt laufenden Ton sofort). Zusätzlich lässt sich in den Einstellungen eine Ruhezeit (z. B. 22:00–07:00) festlegen. Bei Stumm spielt ein Scan nichts am PC, die Seite bietet den Ton am Handy an.
- **Fehlerseite für Beschenkte:** Unbekannte Seiten und Serverfehler zeigen im Browser eine freundliche Seite („Hoppla …“, „Nochmal versuchen“) statt Rohtext; die Abspielseite meldet freundlich, wenn der Ton nicht startet. Ist der PC ganz aus oder nicht im WLAN, kann nur der Browser selbst eine Fehlermeldung zeigen – der Server muss zum Verschenken laufen.
- **Test-Checkliste** (`/checkliste`): führt durch Zertifikat, Android-Schreiben, iPhone-Scannen, Ton am PC und die Schritte vor dem Verschenken. Was der Server selbst erkennt (Sounds, Zertifikat, Adresse, beschriebene/gescannte Sticker, mpv/ffplay) wird automatisch abgehakt, der Rest manuell (gespeichert im Browser).
- **Statischer Export** (`/statisch`, Konsole: `python -m app.features.statisch ziel.zip`): alle Sticker-Seiten und Sounds als ZIP für beliebigen Webspace mit HTTPS (GitHub Pages, Netlify, …), damit Geschenke auch außerhalb des Heimnetzes sprechen. Die „Adresse des Servers“ muss die spätere Webspace-Adresse sein (steht fest auf den Stickern, **vor dem Beschreiben** setzen). Dateinamen sind neutral (ohne Namen), Abspiel-Sperre und Begrüßung-beim-ersten-Mal laufen im Browser des Beschenkten. Hinweis: Wer den Link kennt, kann den Ton abrufen; Statistik und PC-Lautsprecher gibt es im Export nicht.


## Zauberstab

3D-gedruckter Zauberstab mit NFC-Leser (PN532 + ESP32-C3, Bluetooth LE zum Laptop): Bauplan, Teileliste, Verdrahtung in [docs/zauberstab.md](docs/zauberstab.md). Dateien: `zauberstab/firmware`, `zauberstab/bruecke`, `zauberstab/modell`.
