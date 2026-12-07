# Server umziehen (Laptop ↔ Handy)

## Das Problem
Auf jedem NFC-Sticker steht fest eine Adresse, z. B. `http://192.168.178.50:8000/t/ABC123`. Diese Adresse lässt sich nicht aus der Ferne ändern. Der Server auf einem anderen Gerät hat eine andere IP, deshalb werden die Sticker dort nicht gefunden.

## Empfehlung
| Situation | Lösung |
|---|---|
| **Schon beschriebene Sticker** | Der neue Server muss unter **derselben Adresse** (IP + Port) antworten. Immer nur ein Server gleichzeitig im WLAN. |
| **Künftige Sticker** | Entweder dieselbe feste Adresse nutzen (einfach) oder eine **Weiterleitung** (GitHub Pages, `docs/`) – dann reicht es, eine Zeile zu ändern, wenn der Server umzieht. |

### Schritt für Schritt (alte Sticker)
1. **Router:** Dem Laptop per DHCP-Reservierung eine feste IP geben (z. B. `192.168.178.50`) und diese IP aus dem normalen Vergabebereich heraushalten.
2. **Laptop:** Datensicherung herunterladen (*Server umziehen → Sicherung*).
3. **Handy:** App öffnen, *Datensicherung → Importieren*. Die Token bleiben erhalten, ebenso die Einstellung „Adresse des Servers“.
4. **Handy-IP angleichen:** WLAN-Einstellungen des Heimnetzes → IP-Einstellungen → **Statisch** → IP `192.168.178.50`, Gateway = Router, DNS = Router, Präfixlänge 24. „Zufällige MAC“ für dieses WLAN ausschalten. Laptop-Server vorher beenden bzw. Laptop vom WLAN trennen (sonst IP-Konflikt).
5. App öffnen → *Server umziehen* zeigt „✅ passt“. Testscan eines Stickers.
6. Zurück zum Laptop: statische IP am Handy wieder auf „DHCP“ stellen, Laptop mit Datensicherung vom Handy aktualisieren.

### Grenzen
* **Port** muss gleich sein (App: immer 8000). Sticker mit `:8443`/https kann nur der PC-Server (mit Zertifikat) bedienen.
* Sticker mit **https** brauchen ein Zertifikat, das die Android-App nicht hat.
* Ein Namens-Ansatz (z. B. `weihnachtsserver.fritz.box`) funktioniert nur für neue Sticker und nur für Geräte, die der Router unter diesem Namen kennt; mDNS (`.local`) ist auf Android unzuverlässig.

## Weiterleitung für künftige Sticker (optional)
`docs/404.html` + `docs/ziel.json` sind eine statische Seite. Mit GitHub Pages (*Settings → Pages → Branch `main`, Ordner `/docs`*) liegt sie unter `https://<benutzer>.github.io/weihnachtszauber/`. In den Server-Einstellungen diese Adresse als „Adresse des Servers“ eintragen und neue Sticker beschreiben: Sticker-URL ist dann `https://<benutzer>.github.io/weihnachtszauber/t/<TOKEN>`; die Seite lädt `ziel.json` und leitet auf `<url>/t/<TOKEN>` weiter.
Zieht der Server um, ändert man nur `docs/ziel.json` (auf github.com bearbeiten und speichern). Funktioniert nur im Heimnetz; Pages ist bei kostenlosen Konten nur für öffentliche Repositorys verfügbar (das Repository enthält keine Sounds oder Namen, die Daten bleiben im Server).
