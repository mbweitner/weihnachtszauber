# Zauberstab mit NFC-Leser

Ein 3D-gedruckter Zauberstab mit Stern. Tippt man mit dem Stern auf einen NFC-Sticker (NTAG215) auf einem Geschenk, liest ein **PN532** den Sticker, ein **ESP32-C3** meldet den Token per **Bluetooth LE** an den Laptop, und der Server spielt den Zettel ab (PC-Lautsprecher oder Bluetooth-Lautsprecher). Der Stab ist bewusst einfach: kein Licht, kein Motor, keine Schrauben.

```
Sticker --NFC--> PN532 --I2C--> ESP32-C3 --BLE--> Brücke (Laptop) --HTTP--> Server --> Lautsprecher
```

> **Wichtig:** Das Ganze ist nicht mit echter Hardware getestet (Firmware nicht kompiliert, Modell nicht gedruckt). Teile 1× zur Probe aufbauen und erst dann alles verbauen. Die Sticker müssen **NTAG213/215/216** sein. MIFARE Classic liest der Stab absichtlich nicht (5× schnelles Blinken der Platinen-LED).

## 1. Teileliste (Basis)

Die Links sind Amazon.de-Suchen, keine festen Produkte. Vor dem Kauf Maße und Bilder mit der Angabe in der Spalte „Wichtig" vergleichen.

| Menge | Teil | Wichtig | Suche |
|---|---|---|---|
| 1 | ESP32-C3 SuperMini | USB-C, ca. 22,5 × 18 mm, Bluetooth 5 LE | [ESP32-C3 SuperMini](https://www.amazon.de/s?k=ESP32-C3+SuperMini) |
| 1 | PN532 NFC-Modul V3 (Elechouse-Bauform) | ca. 43 × 40 mm, DIP-Schalter für I2C/SPI/HSU, **I2C** einstellen | [PN532 NFC Modul V3](https://www.amazon.de/s?k=PN532+NFC+Modul+V3+Elechouse) |
| 1 | LiPo-Akku 3,7 V, **gemessen 25,5 × 27,5 × 8,2 mm** (der, den du schon hast) | mit Schutzschaltung, Kabel werden gelötet | [LiPo 502535](https://www.amazon.de/s?k=LiPo+Akku+3.7V+502535+400mAh) |
| 1 | TP4056 Lademodul **mit Schutzschaltung** (DW01), USB-C | ca. 26 × 17 mm, Aufdruck „B+ B- OUT+ OUT-" | [TP4056 USB-C mit Schutz](https://www.amazon.de/s?k=TP4056+USB-C+Lademodul+Schutzschaltung) |
| 1 | Mini-Schiebeschalter | Gehäuse ca. 8,5 × 3,7 mm, 3 Pins (SS12D00 o. ä.) | [Mini Schiebeschalter](https://www.amazon.de/s?k=Mini+Schiebeschalter+SS12D00) |
| 1 | Dünne Litze (Silikon, 26–28 AWG) | zum Verdrahten | [Silikonlitze 28AWG](https://www.amazon.de/s?k=Silikonkabel+28AWG+Litze+Set) |
| 1 | Dupont-Kabel-Set (Buchse–Buchse) | optional: PN532 und ESP32 ohne Löten verbinden | [Dupont Kabel female female](https://www.amazon.de/s?k=Dupont+Kabel+Buchse+Buchse+10cm) |
| 1 | Heißkleber (Pistole) oder doppelseitiges Klebeband, dazu Sekundenkleber | Elektronik festkleben, Deckel sichern | [Mini Heißklebepistole](https://www.amazon.de/s?k=Mini+Hei%C3%9Fklebepistole) |
| – | Lötkolben, Lötzinn, Schrumpfschlauch | falls nicht vorhanden | |
| ca. 250 g | PLA oder PETG | | [PLA Filament](https://www.amazon.de/s?k=PLA+Filament+1.75mm) |
| 3+ | **NTAG215-Sticker** (die für die Geschenke) | NICHT MIFARE Classic | [NTAG215 Sticker](https://www.amazon.de/s?k=NTAG215+NFC+Sticker) |

Ohne LED, Vibration und Schrauben. Ein 3D-Drucker mit ca. 200 × 200 mm Druckbett reicht (der Stern ist ca. 126 mm breit, der Griff ca. 121 mm lang, das ganze Stück 230 mm; mit dem Neptune 4 Plus kein Problem).

## 2. Drucken

Dateien: `zauberstab/modell/stl/` (aus `zauberstab/modell/zauberstab.scad`; alle Maße sind Parameter, neu exportieren mit `zauberstab/modell/export.sh`, braucht `openscad`). Die Einbauskizze (`zauberstab/modell/einbauskizze.png`) zeigt, wo welches Teil sitzt.

Der Schaltplan liegt als `zauberstab/schaltplan.png`.

Die Maße der Bauteile sind die von dir gemessenen (Stand 10.12.): PN532 42,8 × 40,6 × 4, ESP32-C3 24,6 × 18,2 × 4,1 inkl. USB-C, Akku 25,5 × 27,5 × 8,2, TP4056 28,2 × 17,2 × 4,3 inkl. USB-C, Schalter 8,6 × 3,9 × 3,7 (Hebel bis 7,5). Um jedes Bauteil sind 0,8 mm Luft (Parameter `c_board`), in Längsrichtung 0,6 mm (`c_len`).

| Datei | Lage | Hinweise |
|---|---|---|
| `stern_boden.stl` | Öffnung nach oben | Wandstärke 2,4 mm, 0,2 mm Schichthöhe, 15 % Füllung, keine Stützen |
| `stern_deckel.stl` | flach, Rand nach oben | **dünn lassen (2 mm Platte)**: je dicker, desto kürzer die NFC-Reichweite |
| `griff.stl` | Öffnung nach oben | Zapfen oben ist hohl |
| `griff_deckel.stl` | flach, Rand nach oben | |

Keine Schrauben: Die Deckel haben einen Steckrand mit 0,25 mm Spiel (Parameter `tol`; sitzt er zu lose, `tol` verkleinern, zu fest: vergrößern). Am Ende je einen Tropfen Sekundenkleber auf den Rand. Das PN532 liegt jetzt auf vier 7 mm hohen Auflagen dicht unter dem Deckel (1 mm Luft), das verbessert die Reichweite. Geprüft habe ich die Passung rechnerisch (Bauteile gegen Teile, keine Überschneidung, auch Deckel und Zapfen), aber nicht gedruckt.

## 3. Verdrahtung und Zusammenbau

Im Stern liegt nur das PN532-Modul (Antenne zeigt zum Deckel, vier Eckhalter halten es, ggf. ein Tropfen Heißkleber). Im Griff liegen von oben nach unten: Leerstrecke für Kabel, ESP32-C3 (quer, USB-C zu einem Fenster in der rechten Seitenwand), Akku, Ladeplatine (USB-C zeigt durch die Endwand). Der Schiebeschalter sitzt rechts neben der Ladeplatine, sein Hebel schaut durch die Endwand. Siehe Einbauskizze. Alles wird mit Heißkleber oder doppelseitigem Klebeband festgeklebt. Die Kabel laufen durch den hohlen Zapfen zwischen Stern und Griff. Der Zapfen wird mit Sekundenkleber in den Kragen des Sterns geklebt.

Schaltplan als Bild: `zauberstab/schaltplan.png`.

**Strom:** Akku → TP4056 (`B+`/`B-`). `OUT+` → Schiebeschalter → `5V`-Pin des ESP32-C3. `OUT-` → `GND`. Geladen wird über USB-C am TP4056 auch bei eingeschaltetem Stab.

**PN532 (DIP-Schalter laut Aufdruck auf I2C stellen, meist SW1 = ON, SW2 = OFF):**

| PN532 | ESP32-C3 SuperMini |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO6 |
| SCL | GPIO7 |
| IRQ | GPIO10 |
| RSTO | nicht anschließen |

Das war alles an Verdrahtung. Der USB-C-Anschluss des ESP32-C3 zeigt zum Fenster in der Seitenwand (zum Nachflashen). Den ersten Flash am besten vor dem Einbau machen.

Reihenfolge: 1. alles auf dem Tisch testen (Abschnitt 6), 2. Kabel auf Länge löten, 3. PN532 in den Stern, 4. ESP32, Akku, Ladeplatine, Schalter in den Griff kleben, 5. Kabel durch den Zapfen, Griff in den Kragen kleben, 6. beide Deckel aufstecken.

## 4. Firmware flashen

```bash
pipx install platformio           # einmalig (Ubuntu: sudo apt install pipx)
cd zauberstab/firmware/zauberstab
pio run -t upload                 # ESP32-C3 per USB-C anschließen
pio device monitor                # zeigt gelesene Sticker
```

Falls der Upload nicht startet: `BOOT` am SuperMini gedrückt halten, kurz `RST` drücken, loslassen. Die eingebaute LED des SuperMini zeigt nur kurz Zustände (im Griff meist nicht sichtbar, `pio device monitor` zeigt mehr): 2× blinken beim Start, 1× lang pro gesendetem Sticker, 3× schnell: kein Laptop verbunden oder keine NDEF-URL, 5× schnell: Sticker ist kein NTAG (z. B. MIFARE Classic). Ob der Zettel spielt, hört man.

## 5. Brücke auf dem Laptop

Die Brücke verbindet sich per BLE mit dem Stab und ruft den Server auf. Sie braucht Bluetooth am Laptop (Ubuntu: BlueZ ist dabei).

```bash
cd zauberstab/bruecke
./run.sh                           # legt .venv an, installiert bleak, startet
./run.sh --server http://127.0.0.1:8000   # nur nötig, wenn die automatische Suche nicht passt
```

Ohne Angabe sucht die Brücke den lokalen Server selbst: zuerst `https://localhost:8443` (das selbst erstellte Zertifikat wird bei `localhost` akzeptiert), dann `http://127.0.0.1:8000`. Beim Start steht „Server: …“ in der Konsole.

Dauerbetrieb als Benutzerdienst: siehe Kommentar in `zauberstab-bruecke.service`. Mit Passwortschutz der Verwaltung (`WZ_ADMIN_PASSWORD`) setzt die Brücke das Passwort aus der gleichen Umgebungsvariablen. Eine feste Adresse geht auch per `WZ_SERVER`.

Der Stab spielt **immer auf dem Server** ab (PC-Lautsprecher bzw. dort angeschlossener Bluetooth-Lautsprecher), unabhängig von der Einstellung „Ausgabe". Begrüßung beim ersten Mal, Abspiel-Sperre, Stumm-Schalter, Testmodus und Statistik gelten wie beim Antippen mit dem Handy. Im öffentlichen Modus (Tunnel, PR #8) gibt es die Schnittstelle bewusst nicht: die Brücke muss auf den **Verwaltungsdienst im Heimnetz** (Port 8000/8443) zeigen, nicht auf den öffentlichen Dienst.

## 6. Ablauf zum Testen (vor dem Verbauen)

1. PN532 + ESP32-C3 auf dem Tisch verdrahten, Firmware flashen, `pio device monitor` öffnen. Einen beschriebenen NTAG215 auflegen: im Monitor erscheint `Sticker: https://…/t/<Token>`.
2. Server und Brücke starten, Sticker auflegen: Zettel läuft.
3. Reichweite prüfen (sollte 2–3 cm durch den 2-mm-Deckel schaffen). Zu schwach? Deckel dünner oder Sticker flacher auflegen; Metall hinter dem Sticker (Geschenkpapier-Folie, Dosen) schirmt ab.
4. Erst danach in den Stern/Griff einbauen.

## Alles mit einem Befehl starten

```bash
./start-zauberstab.sh            # startet Server und Brücke, zeigt die Adressen, Strg+C beendet beides
./start-zauberstab.sh --verknuepfung   # einmalig: Ubuntu-Verknüpfung im Startmenü und auf dem Schreibtisch
```

Das Skript wählt HTTPS (Port 8443), wenn `certs/` vorhanden ist, sonst HTTP (Port 8000), und startet die Brücke mit der passenden Adresse. Es zeigt die Adresse für das Handy und die Sticker (mit der IP des PCs), die Adresse für den PC (`localhost`) und den Link zur Seite `/zauberstab`. Die Meldungen des Servers stehen in `server.log`.

## Status-Seite und Akkustand

Im Server gibt es die Seite **🪄 Zauberstab** (`/zauberstab`, auch unter den Werkzeugen der Startseite). Sie zeigt, ob die Brücke läuft, ob der Stab verbunden ist, den Akkustand und die zuletzt gelesenen Sticker (Zeit, Inhalt, Ergebnis). Die Brücke meldet sich dafür alle 20 Sekunden beim Server. Im öffentlichen Modus gibt es die Seite nicht.

**Akkustand (optional, 2 Widerstände + 1 Kondensator):** Der ESP32-C3 kann die Akkuspannung nur über einen Spannungsteiler messen (der Akku hat bis 4,2 V, der Pin verträgt höchstens 3,3 V).

| Bauteil | Anschluss |
|---|---|
| Widerstand 100 kΩ | von **B+** am TP4056 (also direkt am Akku, vor dem Schalter) zu **GPIO4** |
| Widerstand 100 kΩ | von **GPIO4** zu **GND** |
| Kondensator 100 nF (optional, glättet die Messung) | von **GPIO4** zu **GND** |

Der Teiler zieht rund 20 µA, das ist bei einem 1000-mAh-Akku vernachlässigbar. Danach in `src/main.cpp` `#define AKKU_MESSEN 0` auf `1` setzen und neu flashen. Ohne Teiler (Standard) wird die Akku-Zeile auf der Seite gar nicht angezeigt. Der Ladestand in Prozent ist aus der Spannung geschätzt (Kennlinie einer LiPo-Zelle) und während des Ladens am USB-C-Anschluss zu hoch.

## 7. Technische Details

- **Getestet (12.12.):** Sticker lesen, BLE, Brücke und Ton laufen; BLE-Reichweite ca. 15 m ohne Wand, auch mit Akku.
- **Die IRQ-Leitung (PN532 `IRQ` an GPIO10) ist nötig.** Die Firmware wartet auf diese Leitung, bevor sie den PN532 ausliest. Die Standardabfrage der Adafruit-Bibliothek (ständig das Bereit-Byte per I2C lesen) lief mit dem ESP32-C3 jedes Mal ins Timeout (jeder Suchlauf 4 s, nie ein Tag). Ohne IRQ-Kabel findet die Firmware keine Tags.
- DIP-Schalter am PN532: I2C = Schalter 1 **ON**, Schalter 2 **OFF** (Tabelle auf der Platine prüfen). Falsch gestellt: „PN532 nicht gefunden“.
- Die Beilegkarte des PN532 ist MIFARE Classic, sie wird nicht als Sticker gelesen (es wird nur ihre UID gemeldet; der Server antwortet mit Status `uid`). Verwendbar sind NTAG213/215/216, die im Server beschrieben wurden.
- Diagnose im `pio device monitor`: alle 5 s eine Zeile „läuft (Firmware vN, Suchläufe, Tags, Fehler ACK/Antwort/Lesen, IRQ-Pegel)“. Suchläufe müssen jeweils nur ca. 20 ms dauern.
- BLE-Dienst `6e400001-b5a3-f393-e0a9-e50e24dcca9e`, Gerätename „Zauberstab". Die Eigenschaft `…0003` (Read/Notify) liefert die Akkuspannung in mV (2 Byte little endian, `0xFFFF` = nicht gemessen). Die Eigenschaft `…0002` (Notify) meldet den Token (16 Zeichen, passt in ein BLE-Paket). Rückkanal gibt es nicht; das Ergebnis steht im Log der Brücke.
- Server: `POST /api/zauberstab/scan` mit `{"payload": "<URL oder Token>"}`, Antwort `{"ok":…, "status":…, "text":…}`.
- Der Stab hat keine Kopplung/PIN: jeder in BLE-Reichweite könnte sich verbinden. Das Risiko beschränkt sich darauf, Zettel auf deinem PC abzuspielen, dafür müsste man einen gültigen Token kennen.
