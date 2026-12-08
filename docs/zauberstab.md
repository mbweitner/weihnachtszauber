# Zauberstab mit NFC-Leser

Ein 3D-gedruckter Zauberstab mit Stern. Tippt man mit dem Stern auf einen NFC-Sticker (NTAG215) auf einem Geschenk, liest ein **PN532** den Sticker, ein **ESP32-C3** meldet den Token per **Bluetooth LE** an den Laptop, und der Server spielt den Zettel ab (PC-Lautsprecher oder Bluetooth-Lautsprecher). Eine LED und ein kleiner Vibrationsmotor im Stab zeigen, ob es geklappt hat.

```
Sticker --NFC--> PN532 --I2C--> ESP32-C3 --BLE--> Brücke (Laptop) --HTTP--> Server --> Lautsprecher
                                   ^                    |
                                   +---- Rückmeldung ---+   (LED/Vibration)
```

> **Wichtig:** Das Ganze ist nicht mit echter Hardware getestet (Firmware nicht kompiliert, Modell nicht gedruckt). Teile 1× zur Probe aufbauen und erst dann alles verbauen. Die Sticker müssen **NTAG213/215/216** sein. MIFARE Classic liest der Stab absichtlich nicht (lila Blinken).

## 1. Teileliste

Die Links sind Amazon.de-Suchen, keine festen Produkte. Vor dem Kauf Maße und Bilder mit der Angabe in der Spalte „Wichtig" vergleichen.

| Menge | Teil | Wichtig | Suche |
|---|---|---|---|
| 1 | ESP32-C3 SuperMini | USB-C, ca. 22,5 × 18 mm, Bluetooth 5 LE | [ESP32-C3 SuperMini](https://www.amazon.de/s?k=ESP32-C3+SuperMini) |
| 1 | PN532 NFC-Modul V3 (Elechouse-Bauform) | ca. 43 × 40 mm, DIP-Schalter für I2C/SPI/HSU, **I2C** einstellen | [PN532 NFC Modul V3](https://www.amazon.de/s?k=PN532+NFC+Modul+V3+Elechouse) |
| 1 | LiPo-Akku 3,7 V **502535** (ca. 400 mAh), 5 × 25 × 35 mm | mit Schutzschaltung, Stecker egal (wird gelötet) | [LiPo 502535](https://www.amazon.de/s?k=LiPo+Akku+3.7V+502535+400mAh) |
| 1 | TP4056 Lademodul **mit Schutzschaltung** (DW01), USB-C | ca. 26 × 17 mm, Aufdruck „B+ B- OUT+ OUT-" | [TP4056 USB-C mit Schutz](https://www.amazon.de/s?k=TP4056+USB-C+Lademodul+Schutzschaltung) |
| 1 | Mini-Schiebeschalter | Gehäuse ca. 8,5 × 3,7 mm, 3 Pins (SS12D00 o. ä.) | [Mini Schiebeschalter](https://www.amazon.de/s?k=Mini+Schiebeschalter+SS12D00) |
| 1 | LED (WS2812B 5 mm Durchsteck) | „WS2812B 5mm LED" | [WS2812B 5mm](https://www.amazon.de/s?k=WS2812B+5mm+LED+Durchsteck) |
| 1 | Vibrationsmotor, flach (Coin), 10 mm, 3 V | optional | [Vibrationsmotor 10mm](https://www.amazon.de/s?k=Vibrationsmotor+Coin+10mm+3V) |
| 1 | NPN-Transistor BC337 oder 2N2222, Diode 1N4148, Widerstände 1 kΩ und 330 Ω | nur für den Vibrationsmotor / die LED | [Transistor/Widerstand-Sortiment](https://www.amazon.de/s?k=Widerstand+Sortiment+Transistor+BC337+1N4148) |
| 8 | Blechschrauben 2,5 × 8 mm (Linsenkopf) | Sortiment reicht | [Blechschrauben 2,5 x 8](https://www.amazon.de/s?k=Blechschrauben+2%2C5+x+8+Linsenkopf) |
| 1 | Silikon-Litze 26–28 AWG, dünn, mehrere Farben | zum Verdrahten | [Silikonlitze 28AWG](https://www.amazon.de/s?k=Silikonkabel+28AWG+Litze+Set) |
| – | Lötkolben, Lötzinn, Schrumpfschlauch, Heißkleber oder Doppelklebeband | falls nicht vorhanden | |
| ca. 250 g | PLA oder PETG (Stern am schönsten in transparentem/weißem PLA oder Seide) | | [PLA Filament](https://www.amazon.de/s?k=PLA+Filament+1.75mm) |
| 3+ | **NTAG215-Sticker** (die für die Geschenke) | NICHT MIFARE Classic | [NTAG215 Sticker](https://www.amazon.de/s?k=NTAG215+NFC+Sticker) |

Ein 3D-Drucker mit ca. 200 × 200 mm Druckbett reicht (der Stern ist 122 mm breit, der Griff ca. 145 mm lang).

## 2. Drucken

Dateien: `zauberstab/modell/stl/` (aus `zauberstab/modell/zauberstab.scad`, Maße dort als Parameter änderbar; neu exportieren mit `zauberstab/modell/export.sh`, braucht `openscad`).

| Datei | Lage | Hinweise |
|---|---|---|
| `stern_boden.stl` | Öffnung nach oben | Wandstärke 2,4 mm, 0,2 mm Schichthöhe, 15 % Füllung, keine Stützen |
| `stern_deckel.stl` | flach | **dünn lassen (2 mm)**: je dicker, desto kürzer die NFC-Reichweite. Helles/transparentes Filament lässt die LED durchscheinen |
| `griff.stl` | Öffnung nach oben | Zapfen oben ist hohl; ggf. 2 Schichten mehr Wand |
| `griff_deckel.stl` | flach | |

Die Maße der Teile habe ich per Rechnung geprüft (Platinen passen in den Stern, Zapfen passt in den Kragen), aber nicht gedruckt. Beim ersten Druck die Toleranz `tol`/Lochmaße ggf. anpassen. `zauberstab/modell/vorschau.png` zeigt die Gesamtansicht.

## 3. Verdrahtung

Alle Bauteile werden gelötet. Maße im Griff (von oben nach unten): ESP32-C3, Akku, Ladeplatine, unten die Endwand mit Schlitz für USB-C und Schalter. Im Stern liegt nur das PN532-Modul (Antenne zeigt zum Deckel), die LED sitzt im oberen Zacken, der Vibrationsmotor wird in einen unteren Zacken geklebt. Die Kabel laufen durch den hohlen Zapfen zwischen Stern und Griff.

**Strom:** Akku → TP4056 (`B+`/`B-`). `OUT+` → Schiebeschalter → `5V`-Pin des ESP32-C3. `OUT-` → `GND`. Geladen wird über USB-C am TP4056 auch bei eingeschaltetem Stab.

**PN532 (DIP-Schalter laut Aufdruck auf I2C stellen, meist SW1 = ON, SW2 = OFF):**

| PN532 | ESP32-C3 SuperMini |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO6 |
| SCL | GPIO7 |
| IRQ | GPIO10 |
| RSTO | nicht anschließen (GPIO5 ist im Code nur als Reset-Pin vorgesehen) |

**LED (WS2812B):** `DIN` → 330 Ω → GPIO3, `VDD` → 3V3, `GND` → GND.

**Vibrationsmotor (optional):** Motor `+` → 3V3, Motor `−` → Kollektor BC337; Emitter → GND; Basis → 1 kΩ → GPIO4; Diode 1N4148 antiparallel am Motor (Kathode an 3V3). Ohne Motor `PIN_VIBRATION` einfach unbeschaltet lassen.

Der USB-C-Anschluss des ESP32-C3 zeigt zu einem Fenster in der Seitenwand des Griffs (zum Nachflashen). Der erste Flash geschieht am besten vor dem Einbau.

## 4. Firmware flashen

```bash
pipx install platformio           # einmalig (Ubuntu: sudo apt install pipx)
cd zauberstab/firmware/zauberstab
pio run -t upload                 # ESP32-C3 per USB-C anschließen
pio device monitor                # zeigt gelesene Sticker
```

Falls der Upload nicht startet: `BOOT` am SuperMini gedrückt halten, kurz `RST` drücken, loslassen. LED-Bedeutungen:

| Anzeige | Bedeutung |
|---|---|
| 1× blau beim Einschalten | bereit |
| rotes Aufblitzen alle 3 s | nicht mit dem Laptop verbunden |
| weiß beim Scannen, dann grün + kurzes Brummen | Zettel läuft |
| 2× rot | Sticker dem Server unbekannt |
| 2× gelb | Sticker noch ohne Zettel (oder keine NDEF-URL gefunden) |
| 3× lila | noch gesperrt (Abspiel-Sperre) |
| 2× blau | Lautsprecher am PC ist stumm |
| 4× schnell rot | Serverfehler / Abspielprogramm fehlt |
| 1× lila lang | Sticker ist kein NTAG (z. B. MIFARE Classic) |

## 5. Brücke auf dem Laptop

Die Brücke verbindet sich per BLE mit dem Stab und ruft den Server auf. Sie braucht Bluetooth am Laptop (Ubuntu: BlueZ ist dabei).

```bash
cd zauberstab/bruecke
./run.sh                           # legt .venv an, installiert bleak, startet
./run.sh --server http://127.0.0.1:8000
```

Dauerbetrieb als Benutzerdienst: siehe Kommentar in `zauberstab-bruecke.service`. Mit Passwortschutz der Verwaltung (`WZ_ADMIN_PASSWORD`) setzt die Brücke das Passwort aus der gleichen Umgebungsvariablen. Läuft der Server mit HTTPS (`certs/`), `--server https://localhost:8443` verwenden.

Der Stab spielt **immer auf dem Server** ab (PC-Lautsprecher bzw. dort angeschlossener Bluetooth-Lautsprecher), unabhängig von der Einstellung „Ausgabe". Begrüßung beim ersten Mal, Abspiel-Sperre, Stumm-Schalter, Testmodus und Statistik gelten wie beim Antippen mit dem Handy. Im öffentlichen Modus (Tunnel, PR #8) gibt es die Schnittstelle bewusst nicht: die Brücke muss auf den **Verwaltungsdienst im Heimnetz** (Port 8000/8443) zeigen, nicht auf den öffentlichen Dienst.

## 6. Ablauf zum Testen (vor dem Verbauen)

1. PN532 + ESP32-C3 + LED auf dem Tisch verdrahten, Firmware flashen, `pio device monitor` öffnen. Einen beschriebenen NTAG215 auflegen: im Monitor erscheint `Sticker: https://…/t/<Token>`.
2. Server und Brücke starten, Sticker auflegen: Zettel läuft, LED grün.
3. Reichweite prüfen (sollte 2–3 cm durch den 2-mm-Deckel schaffen). Zu schwach? Deckel dünner oder Sticker flacher auflegen; Metall hinter dem Sticker (Geschenkpapier-Folie, Dosen) schirmt ab.
4. Erst danach in den Stern/Griff einbauen.

## 7. Technische Details

- BLE-Dienst `6e400001-b5a3-f393-e0a9-e50e24dcca9e`, Gerätename „Zauberstab". `…0002` (Notify) meldet den Token (16 Zeichen, passt in ein BLE-Paket), `…0003` (Write, 1 Byte) nimmt die Rückmeldung an: 0 ok, 1 unbekannt, 2 leer, 3 gesperrt, 4 stumm, 5 Fehler.
- Server: `POST /api/zauberstab/scan` mit `{"payload": "<URL oder Token>"}`, Antwort `{"ok":…, "status":…, "text":…}`.
- Der Stab hat keine Kopplung/PIN: jeder in BLE-Reichweite könnte sich verbinden. Das Risiko beschränkt sich darauf, Zettel auf deinem PC abzuspielen, dafür müsste man einen gültigen Token kennen.
