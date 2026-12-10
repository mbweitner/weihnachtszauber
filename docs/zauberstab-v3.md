# Zauberstab V3 (schlank, für kleine Hände)

Dritte Bauvariante: der Griff ist nur noch **22,4 × 10 mm** dünn (V2: 33 × 16). Dafür wohnen Akku und ESP32-C3 im verlängerten Hals direkt unter dem Stern, im Griff liegen nur noch die Ladeplatine und der Schalter. Elektronik, Verdrahtung und Firmware bleiben gleich ([zauberstab.md](zauberstab.md), `zauberstab/schaltplan.png`). Modell: `zauberstab/modell/zauberstab_v3.scad`, STL in `zauberstab/modell/stl/v3/`, Skizze `zauberstab/modell/einbauskizze_v3.png`.

## Aufbau

- **Stern + Hals** (ein Teil, ein Deckel): PN532 in der Mitte auf zwei Rastzapfen, darunter der ESP32-C3 (USB-C zu einem Fenster in der Seitenwand, zum Nachflashen), darunter der Akku. Hals 33 mm breit, 16 mm dick, danach Verjüngung auf Griffbreite.
- **Griff** (ca. 104 mm lang, 22,4 × 10 mm): oben ein hohler Zapfen für die Kabel (4 Stück zum Hals), darunter Platz für den Schiebeschalter (Hebel durch die Seitenwand) und unten die Ladeplatine TP4056 mit USB-C durch die Endwand.
- Der ganze Stab ist ca. 266 mm lang. Der Stern wiegt etwas mehr als bei V2 (Akku und ESP32 sitzen dort), der Griff ist dafür deutlich dünner (Umfang ca. 65 statt ca. 95 mm).
- Rund für Kleinkinder: Spitzen 3,5 mm Radius, Täler 3 mm, Griffende kräftig gerundet, Kanten am Boden und an der Front gerundet, keine Handschlaufe, keine Schrauben.

## Rastzapfen verbessert (gilt auch für V2)

Der Probedruck hat gezeigt: Lochlage passt, aber kein Einrasten und etwas Spiel. Jetzt: Zapfen 2,75 mm statt 2,5 mm im 3,0-mm-Loch (kaum Spiel), Rastnase 3,7 mm statt 3,5 mm mit der Unterkante direkt auf der Platine, schmalerer Schlitz (0,6 mm). Zusätzlich drücken zwei Rippen am Deckel die Platine an den beiden freien Ecken auf die Auflagen, dadurch kann nichts mehr wackeln, auch wenn die Platinendicke von den angenommenen 1,6 mm abweicht. `pruefkoerper.stl` gibt es neu in `stl/v2/` und `stl/v3/` (identisch), PETG empfohlen.

## Wichtig bei Kleinkindern

Der Stab enthält einen LiPo-Akku. **Beide Deckel und den Griffzapfen mit Sekundenkleber dauerhaft verkleben.** Vor der Übergabe an Kanten, Zug und Drehung prüfen und den Stab nur unter Aufsicht benutzen lassen.

## Zu prüfen (nicht getestet)

- **Reichweite:** Der Akku (Metall) liegt ca. 26 mm von der PN532-Platine entfernt. Das sollte die Antenne kaum stören. Bitte vor dem Verkleben auf dem Tisch testen, ob Sticker weiterhin 2–3 cm weit gelesen werden.
- **Kabel:** Vom PN532 zum ESP32 (5 kurze Kabel, ca. 4 cm) und vom Hals durch den Zapfen zum Griff (4 Kabel: Akku +/−, Schalter/ESP). Die Kabel liegen über dem Akku (3,8 mm Luft bis zum Deckel).
- **Schalter:** Er sitzt mit dem Hebel in der Seitenwand des Griffs. Falls der Schalter nicht passt, lässt sich die Position im SCAD (`d_sw`) ändern.
- Drucken: `stern_boden.stl` ist 126 × 161 mm groß, passt auf den Neptune 4 Plus (320 mm Bett).
