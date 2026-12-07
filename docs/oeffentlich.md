# Weihnachtszauber öffentlich erreichbar machen

Ziel: Die Sticker funktionieren auch bei Verwandten außerhalb deines WLANs. Kosten: 0 €.
Die **Verwaltung bleibt im Heimnetz**; ins Internet kommt nur die Abspielseite eines Stickers.

## ⚠️ Zuerst: Die Adresse steht fest auf den Stickern
Die Adresse (z. B. `https://dein-laptop.tailnet-1234.ts.net`) wird auf jeden Sticker geschrieben. Ändert sie sich, müssen **alle Sticker neu beschrieben** werden. Also: erst Einrichtung durchführen, Adresse ansehen, in den Einstellungen („Adresse des Servers“) prüfen – **dann** erst Sticker beschreiben. Sticker mit der Adresse aus einem früheren Test sind nutzlos.

Außerdem: Der Laptop (bzw. Raspberry Pi) muss **eingeschaltet und online** sein, wenn jemand einen Sticker antippt. Am Raspberry Pi ist das später einfacher (läuft sparsam durch). Der Umzug dorthin klappt mit demselben Skript; die Adresse bleibt nur gleich, wenn du denselben Tailscale-Gerätenamen behältst (Gerät auf dem Pi mit dem Namen des alten Geräts anlegen, altes Gerät vorher in der Tailscale-Verwaltung löschen).

Sticker: Die vorhandenen MIFARE-Classic-Sticker taugen nicht; nimm **NTAG215** (oder 213/216).

## Einrichtung (Ubuntu / Raspberry Pi OS)
```bash
cd weihnachtszauber
scripts/oeffentlich.sh
```
Das Skript:
1. richtet die Python-Umgebung ein,
2. installiert (nach Rückfrage) Tailscale und meldet dich an (kostenloses Konto nötig),
3. legt zwei Dienste an, die beim Start automatisch laufen:
   - `weihnachtszauber-public`: nur auf `127.0.0.1:8100`, nur Abspielseiten,
   - `weihnachtszauber`: die normale Verwaltung im Heimnetz (optional mit Passwort),
4. schaltet **Tailscale Funnel** auf Port 8100 (HTTPS-Zertifikat kommt automatisch),
5. prüft von außen, dass Verwaltung & Co. wirklich gesperrt sind, und zeigt deine Adresse.

In deinem Tailscale-Konto müssen einmalig **MagicDNS**, **HTTPS Certificates** und **Funnel** erlaubt werden; das Skript zeigt die Links. (Tailscale Funnel ist für persönliche Nutzung kostenlos; die Bandbreite ist begrenzt – für ein paar Sprachnachrichten reicht das.)

Alternative **Cloudflare Tunnel** (`--tunnel cloudflare`): braucht eine eigene Domain (ca. 10 €/Jahr), dafür nicht an Tailscale gebunden. Die Schnell-Variante ohne Domain hat jedes Mal eine neue Adresse und ist für Sticker **ungeeignet**.

Danach in der Verwaltung → ⚙ Einstellungen → *Adresse des Servers* die ausgegebene Adresse prüfen (das Skript setzt sie als Vorgabe).

## Was ist öffentlich, was nicht?
| Öffentlich (über den Tunnel) | Nur im Heimnetz |
|---|---|
| `/t/<token>` Abspielseite | Sticker-Liste, Zuordnung, Schreiben |
| die Audiodatei **dieses** Stickers (`/t/<token>/a/<id>`) | Sounds/Import, Statistik, PDF, Backup, Einstellungen, alle `/api/…` |

- Abgesichert wird im Programm selbst (`WZ_MODE=public`): jede andere Adresse antwortet mit 404, auch `?admin=1` wirkt öffentlich nicht, und der Ton läuft nie am PC-Lautsprecher.
- Die Tokens neu angelegter Sticker sind 16 Zeichen lang (zufällig, ca. 95 Bit). **Bereits angelegte, kürzere Tokens bleiben gültig**, sind aber mit dem Ratelimit unten praktisch nicht erratbar.
- **Ratelimit:** je Besucher höchstens 60 Anfragen/Minute; nach 10 falschen Tokens in 10 Minuten wird dieser Besucher kurz gesperrt (Meldung 429); insgesamt höchstens 200 falsche Tokens pro Stunde.
- Audiodateien sind nur über den jeweiligen Sticker erreichbar, nicht mehr über durchnummerierte Adressen. Wer den Sticker-Link hat, kann aber natürlich den Ton hören – das ist der Sinn.
- Zusätzlich: Sicherheits-Header, kein Suchmaschinen-Index (`robots.txt`), keine API-Dokumentation.
- Optional **Passwort für die Verwaltung** im Heimnetz: das Skript fragt danach (`WZ_ADMIN_PASSWORD` in `/etc/weihnachtszauber.env`). Abspielseiten bleiben ohne Passwort.

## Prüfen, ändern, abschalten
```bash
scripts/oeffentlich.sh --pruefen https://deine-adresse     # von außen prüfen
systemctl status weihnachtszauber-public weihnachtszauber
journalctl -u weihnachtszauber-public -n 50
sudo tailscale funnel status
scripts/oeffentlich.sh --entfernen                         # alles wieder abschalten
```
Notfall-Aus nur für das Internet: `sudo tailscale funnel reset` (Verwaltung im Heimnetz läuft weiter).

## Grenzen / ehrlich gesagt
- Die Dateien enthalten persönliche Namen. Wer den Link eines Stickers kennt, kann die Nachricht hören; wer ihn nicht kennt, kann ihn praktisch nicht erraten.
- Tailscale/Cloudflare sehen den Verkehr (HTTPS endet dort bzw. bei Tailscale auf deinem Gerät mit deren Relays); das ist bei diesen Diensten so.
- iPhone/Android öffnen die Adresse von selbst; iOS braucht trotzdem einen Tipp auf „Abspielen“.
- Das Skript und die Abschottung sind mit automatischen Tests geprüft; Tunnel, systemd und Tailscale-/Cloudflare-Einrichtung wurden in der Entwicklungsumgebung **nicht** auf einem echten Rechner ausprobiert. Bitte nach der Einrichtung `--pruefen` laufen lassen und einen Sticker vom Handy **im Mobilfunknetz (WLAN aus)** testen, bevor alle beschriftet werden.
