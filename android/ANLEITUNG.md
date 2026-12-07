# Weihnachtszauber als Android-App

Die App enthält **denselben Server** (der Python-Code aus `app/`, über [Chaquopy](https://chaquo.com/chaquopy/)) und liest/beschreibt Sticker über die **native Android-NFC-Schnittstelle**. Dadurch sind weder HTTPS noch ein Zertifikat nötig. Beschenkte brauchen keine App: Sticker mit iPhone oder Android antippen öffnet die Adresse des Servers im Browser.

## Installieren

**Variante A – APK von GitHub:** Im Repository unter *Releases → „Android-App (aktuell)“* (oder *Actions → Android-APK → Artefakt*) `weihnachtszauber.apk` laden.

**Variante B – vom eigenen Server:** Läuft der Server schon (PC oder ein anderes Handy mit der App), im Browser `http://<Server-Adresse>:8000/app` öffnen, dort herunterladen oder den QR-Code scannen. Die App verteilt sich so selbst weiter. Auf dem PC-Server die APK vorher als `data/weihnachtszauber.apk` ablegen.

Dann: Datei öffnen → „Unbekannte Apps installieren“ für Browser/Dateien-App erlauben → ggf. Play-Protect-Warnung mit „Trotzdem installieren“ bestätigen (Debug-Signatur, kein Play Store). Beim Start Benachrichtigungen erlauben: Der Server läuft als Vordergrunddienst („Beenden“ in der Benachrichtigung).

Mindestens Android 10 (API 29), Handy mit NFC.

## Bedienung

* App öffnen: Die gewohnte Oberfläche erscheint (Sounds importieren, Sticker anlegen, Schreiben, Prüfen & Zurücksetzen, PDF, Statistik …).
* **Schreiben / Prüfen / Zurücksetzen / Schreibschutz** laufen über die native NFC-API (inkl. Captcha-Bestätigung für dauerhaften Schreibschutz). Unter „Sticker prüfen“ zeigt die App zusätzlich Chip-Typ, Speichergröße und echten Sperrstatus.
* Ton läuft immer auf dem Handy, das den Sticker scannt (Bluetooth-Lautsprecher einfach mit diesem Handy koppeln). Ein „Ton am PC“ (mpv/ffplay) gibt es in der App nicht.
* Datei-Importe (MP3, Bilder) per Dateiauswahl; Exporte (CSV, PDF, Sicherung, statischer Export) landen in *Downloads*.
* Ohne ffmpeg gibt es in der App keine automatische Lautstärke-Angleichung; die PDF-Vorschau-Funktion braucht `pypdfium2` und ist in der App nicht enthalten (das PDF selbst funktioniert).

## Stabile Adresse (wichtig!)

Auf den Stickern steht die Adresse des Servers, z. B. `http://192.168.1.60:8000/t/<Token>`. Ändert sich die IP des Handys, funktionieren alle Sticker nicht mehr.

1. Handy ins heimische WLAN (nicht Gastnetz).
2. Im Router für **dieses Handy eine feste IP (DHCP-Reservierung)** vergeben (Handy-WLAN-Einstellung: „Private/zufällige MAC-Adresse“ für dieses WLAN **ausschalten**, sonst erkennt der Router es nicht wieder).
3. Adresse in der App unter *Einstellungen → Adresse des Servers* eintragen (z. B. `http://192.168.1.60:8000`), **bevor** Sticker beschrieben werden.
4. Der Server läuft nur, solange die App-Benachrichtigung da ist: Akku-Optimierung für die App ausschalten, Handy beim Einsatz im WLAN lassen (Handy-Hotspot oder mobile Daten gehen nicht).

Soll das Ganze zusätzlich außer Haus funktionieren, siehe den „Statischen Export“ in der Weboberfläche.

## Vom Laptop aufs Handy umziehen (und zurück)

Sticker, die der Laptop-Server beschrieben hat, tragen dessen Adresse. In der App (oder am Laptop) unter **🚚 Server umziehen**: Sicherung einspielen (Token bleiben erhalten), die Seite zeigt, ob die Sticker-Adresse zu diesem Server passt, und erklärt, welche feste IP das Handy dafür bekommen muss. Details: [docs/UMZIEHEN.md](../docs/UMZIEHEN.md).

## Selbst bauen

```bash
cd android
./gradlew assembleDebug        # benötigt JDK 17 + Android SDK (ANDROID_HOME)
# → app/build/outputs/apk/debug/app-debug.apk
```

Oder in Android Studio den Ordner `android/` öffnen. Der Python-Code wird beim Bauen aus `../app` kopiert (eine Quelle für PC und App). Unter GitHub baut `.github/workflows/android.yml` bei jeder Änderung automatisch.

## Technik

* `ServerService` (Vordergrunddienst, Wake-/WLAN-Lock) startet uvicorn über `android_main.py` auf Port 8000, `0.0.0.0`.
* `MainActivity`: WebView auf `http://127.0.0.1:8000`, Dateiauswahl, Downloads.
* `NfcBridge` + `app/static/nfc-android.js`: stellt `NDEFReader` (Web-NFC-API) bereit und ruft die Android-NFC-API (Reader-Mode, `Ndef`, `NdefFormatable`) auf – die Web-Seiten bleiben unverändert.
* Abhängigkeiten sind auf reines Python festgelegt (FastAPI 0.110 mit pydantic 1.10), damit nichts nativ kompiliert werden muss.
