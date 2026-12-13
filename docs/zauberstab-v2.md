# Zauberstab V2 (für Kleinkinder)

Zweite Bauvariante nach dem Probedruck von V1. Elektronik, Verdrahtung und Firmware bleiben gleich (siehe [zauberstab.md](zauberstab.md) und `zauberstab/schaltplan.png`). Geändert ist nur das 3D-Modell: `zauberstab/modell/zauberstab_v2.scad`, fertige STL in `zauberstab/modell/stl/v2/`, Einbauskizze `zauberstab/modell/einbauskizze_v2.png`.

## Was ist neu

- **PN532 rastet ein, ohne Kleben.** Im Stern stehen zwei federnde Zapfen genau in den beiden diagonalen Befestigungslöchern der Platine. Sie haben eine kleine Rastnase und einen Schlitz. Die Platine wird von oben aufgedrückt und sitzt fest. Sie liegt auf 7 mm hohen Auflagen, damit die Bauteile 1 mm unter dem Deckel bleiben, und an den beiden anderen Ecken halten Anschläge sie in Position.
- **Längerer Griff:** 160 mm statt 120 mm (die Strecke vor dem Akku ist 70 statt 30 mm lang).
- **ESP32-Fach weiter oben (13.12.):** Das Fach für den ESP32-C3 beginnt 28 mm unter dem oberen Griffende (`esp_d` in `zauberstab_v2.scad`), nicht mehr direkt am Akku. Dazwischen sind 46 mm Platz für die Kabel. Außenmaße, Deckel, Akku, TP4056, Schalter und Ladebuchse sind unverändert. Das USB-C-Fenster des ESP32 wandert mit. Der ganze Stab ist ca. 272 mm lang, der Griff passt gut in eine Kinderhand.
- **Engere Passungen:** 0,5 mm Luft um die Bauteile statt 0,8 mm, dazu Klemmrippen für Akku, ESP32-C3 und TP4056. Sie sollen ohne Heißkleber halten, bei Bedarf trotzdem etwas Heißkleber dazu.
- **Kindgerecht:** Spitzen des Sterns mit 3,5 mm Radius abgerundet, Täler mit 3 mm, Boden und Frontkante des Deckels gerundet, Griffende kräftig gerundet (8 mm). Keine Handschlaufe (Strangulationsgefahr), keine losen Kleinteile, keine Schrauben.

## Rastzapfen verbessert (nach dem ersten Probedruck)

Lochlage passte, aber es gab kein Einrasten und etwas Spiel. Jetzt: Zapfen 2,75 mm im 3,0-mm-Loch (kaum Spiel), Rastnase 3,7 mm mit der Unterkante direkt auf der Platine, Schlitz 0,6 mm. Zusätzlich drücken zwei Rippen am Deckel die Platine an den beiden freien Ecken auf die Auflagen, dadurch wackelt nichts mehr. Bitte `pruefkoerper.stl` neu drucken (PETG).

## Wichtig bei Kleinkindern

Der Stab enthält einen LiPo-Akku. Deshalb **beide Deckel und den Griffzapfen mit Sekundenkleber dauerhaft verkleben**, so dass sich nichts öffnen lässt. Geladen wird über die USB-C-Buchse am Griffende. Vor der Übergabe an das Kind einmal mit der Hand an allen Kanten entlangfahren, ob nichts spitz oder rau ist, und kräftig ziehen und drehen: nichts darf sich lösen. Der Stab ist kein Spielzeug nach EN 71, das Kind sollte ihn nur unter Aufsicht benutzen.

## Drucken (Neptune 4 Plus)

| Datei | Lage | Hinweise |
|---|---|---|
| `pruefkoerper.stl` | flach | **Zuerst drucken (ca. 10 Minuten):** Platte mit den beiden Zapfen. Echte PN532-Platine aufdrücken: soll mit leichtem Klick einrasten und nicht wackeln |
| `stern_boden.stl` | Öffnung nach oben | PETG empfohlen (Zapfen federn, PLA bricht leichter), 0,2 mm Schichthöhe, 3 Wände, 15 % Füllung |
| `stern_deckel.stl` | flach, Rand nach oben | Platte dünn lassen (2 mm), sonst sinkt die NFC-Reichweite |
| `griff.stl` | Öffnung nach oben | |
| `griff_deckel.stl` | flach, Rand nach oben | |

## Die Lochmaße der Platine bitte nachmessen

Die Lage und Größe der Befestigungslöcher habe ich aus deinem Foto abgeleitet (Münze als Maßstab), das ist auf etwa ±0,5 mm genau. Im Modell stehen sie als Parameter oben in `zauberstab_v2.scad` (`hole_d`, `hole1`, `hole2`). Gemessen werden: Lochdurchmesser, und Abstand der Lochmitte von den beiden nächsten Kanten, für beide Löcher. Mit dem Probedruck siehst du sofort, ob es passt. Passt es nicht, ändere ich die Zahlen.

## Zusammenbau

1. Kabel von **unten** durch die Pads (SCL, SDA, VCC, GND, IRQ) des PN532 stecken, oben verlöten und bündig abschneiden. Die Bauteil-Seite (Chip, DIP-Schalter) zeigt später zum Deckel, die Pads zum Griff.
2. DIP-Schalter auf I2C stellen.
3. Platine von oben auf die Zapfen drücken, Kabel durch die Öffnung im Kragen nach unten führen.
4. Griffteile einbauen, Kabel durch den Zapfen, Griffzapfen in den Kragen kleben, beide Deckel aufstecken und verkleben.
