// Weihnachtszauber – Zauberstab
// Liest NFC-Sticker (NTAG213/215/216 mit NDEF-URL .../t/<Token>) mit einem PN532 und meldet den Token
// per Bluetooth LE an die Brücke auf dem Laptop. Basisausstattung: keine LED, kein Motor.
// Zur Kontrolle blinkt nur die eingebaute LED des ESP32-C3 kurz bei jedem gesendeten Sticker (PIN_STATUS_LED, abschaltbar).
//
// BLE: Gerätename "Zauberstab"
//   Service  6e400001-b5a3-f393-e0a9-e50e24dcca9e
//   SCAN     6e400002-…  (Notify)  Inhalt des Stickers, UTF-8, höchstens 20 Zeichen (der Token hat 16)
#include <Adafruit_PN532.h>
#include <Arduino.h>
#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <Wire.h>

// ---- Anschlüsse (ESP32-C3 SuperMini) ----
#define PIN_SDA 6
#define PIN_SCL 7
#define PIN_PN532_IRQ 10
#define PIN_PN532_RST 5    // nur ein freier Pin, der Adafruit-Treiber schaltet ihn; muss nicht verdrahtet sein
#define PIN_STATUS_LED 8   // eingebaute LED des SuperMini (leuchtet bei LOW); -1 = nichts blinken lassen

#define SERVICE_UUID "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define SCAN_UUID "6e400002-b5a3-f393-e0a9-e50e24dcca9e"

Adafruit_PN532 nfc(PIN_PN532_IRQ, PIN_PN532_RST, &Wire);
BLECharacteristic *scanChar;
volatile bool connected = false;

void flash(int n = 1, int ms = 80) {
  if (PIN_STATUS_LED < 0) return;
  for (int i = 0; i < n; i++) { digitalWrite(PIN_STATUS_LED, LOW); delay(ms); digitalWrite(PIN_STATUS_LED, HIGH); delay(ms); }
}

class ServerCb : public BLEServerCallbacks {
  void onConnect(BLEServer *) override { connected = true; }
  void onDisconnect(BLEServer *) override { connected = false; BLEDevice::startAdvertising(); }
};

// NDEF-URI-Präfixe laut NFC-Forum
static const char *PREFIX[] = {"", "http://www.", "https://www.", "http://", "https://"};

// Liest die erste NDEF-URI eines NTAG (ab Seite 4). Gibt true zurück, wenn eine URI gefunden wurde.
bool readNdefUri(String &out) {
  uint8_t buf[128];
  int have = 0;
  for (int page = 4; page < 4 + 32 && have < (int)sizeof(buf); page++) {
    uint8_t p[4];
    if (!nfc.mifareultralight_ReadPage(page, p)) return false;
    memcpy(buf + have, p, 4);
    have += 4;
    if (have >= 4 && buf[0] == 0x03) {  // Länge des NDEF-TLV bekannt -> genug gelesen?
      int hdr = (buf[1] == 0xFF) ? 4 : 2;
      int len = (buf[1] == 0xFF) ? (buf[2] << 8 | buf[3]) : buf[1];
      if (have >= hdr + len) break;
    }
  }
  if (have < 6 || buf[0] != 0x03) return false;
  int i = (buf[1] == 0xFF) ? 4 : 2;
  uint8_t flags = buf[i++];
  bool shortRec = flags & 0x10;
  uint8_t typeLen = buf[i++];
  uint32_t payLen = shortRec ? buf[i++] : 0;
  if (!shortRec) return false;
  if (flags & 0x08) i += 1;  // ID-Länge (selten)
  if (typeLen != 1 || buf[i] != 'U') return false;
  i++;
  if (payLen < 2 || i + (int)payLen > have) return false;
  uint8_t pre = buf[i++];
  out = (pre < 5) ? PREFIX[pre] : "";
  for (uint32_t k = 1; k < payLen; k++) out += (char)buf[i++];
  return true;
}

// Aus ".../t/<Token>" den Token holen (passt in 20 Byte); sonst die ersten 20 Zeichen.
String toPayload(const String &uri) {
  int p = uri.indexOf("/t/");
  if (p >= 0) {
    String t = uri.substring(p + 3);
    int e = 0;
    while (e < (int)t.length() && isalnum((unsigned char)t[e])) e++;
    if (e > 0) return t.substring(0, e);
  }
  return uri.substring(0, 20);
}

void setup() {
  Serial.begin(115200);
  // USB-CDC des ESP32-C3: Der Monitor verbindet sich erst nach dem Start, deshalb kurz warten und Meldungen wiederholen
  for (uint32_t t = millis(); !Serial && millis() - t < 4000;) delay(10);
  delay(300);
  Serial.println("Zauberstab startet");
  if (PIN_STATUS_LED >= 0) { pinMode(PIN_STATUS_LED, OUTPUT); digitalWrite(PIN_STATUS_LED, HIGH); }

  pinMode(PIN_PN532_IRQ, INPUT_PULLUP);
  nfc.begin();                       // ruft intern Wire.begin() mit den Standardpins (GPIO8/9) auf ...
  Wire.end();                        // ... deshalb den Bus neu auf unsere Pins legen
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(100000);
  Wire.setTimeOut(100);               // der PN532 hält die Taktleitung beim Rechnen fest (Clock-Stretching)
  uint32_t ver = nfc.getFirmwareVersion();
  if (!ver) {
    while (true) {
      Serial.println("PN532 nicht gefunden – Kabel (SDA=GPIO6, SCL=GPIO7, IRQ=GPIO10, 3V3, GND) und DIP-Schalter (I2C) prüfen");
      // I2C-Scan: der PN532 muss als 0x24 erscheinen. Keine Geräte = SDA/SCL/Strom/DIP-Schalter, 0x24 da = IRQ-Leitung prüfen
      int n = 0;
      for (uint8_t a = 1; a < 127; a++) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { Serial.printf("  I2C-Gerät gefunden: 0x%02X\n", a); n++; } }
      if (!n) Serial.println("  I2C-Scan: kein Gerät gefunden");
      Serial.printf("  IRQ-Pegel (GPIO%d): %d (im Ruhezustand sollte 1 sein)\n", PIN_PN532_IRQ, digitalRead(PIN_PN532_IRQ));
      for (int i = 0; i < 3; i++) flash(1, 300);
    }
  }
  Serial.printf("SAMConfig: %s\n", nfc.SAMConfig() ? "ok" : "FEHLER");
  nfc.setPassiveActivationRetries(0x01);  // der PN532 sucht je Versuch ca. 150 ms; 1 Versuch passt zum Timeout unten

  BLEDevice::init("Zauberstab");
  BLEDevice::setMTU(185);
  BLEServer *srv = BLEDevice::createServer();
  srv->setCallbacks(new ServerCb());
  BLEService *svc = srv->createService(SERVICE_UUID);
  scanChar = svc->createCharacteristic(SCAN_UUID, BLECharacteristic::PROPERTY_NOTIFY | BLECharacteristic::PROPERTY_READ);
  scanChar->addDescriptor(new BLE2902());
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
  flash(2);
  Serial.printf("Zauberstab bereit (PN532 Firmware %d.%d)\n", (int)((ver >> 16) & 0xFF), (int)((ver >> 8) & 0xFF));
}

String lastPayload;
uint32_t lastSent = 0, lastBlink = 0;

uint32_t lastBeat = 0, polls = 0, hits = 0, pollMs = 0, maxPollMs = 0;
void loop() {
  if (millis() - lastBeat > 5000) { lastBeat = millis(); Serial.printf("läuft (Firmware v4, %lu s, Suchläufe: %lu, Tags: %lu, letzter Lauf %lu ms, längster %lu ms), BLE %s\n", (unsigned long)(millis() / 1000), (unsigned long)polls, (unsigned long)hits, (unsigned long)pollMs, (unsigned long)maxPollMs, connected ? "verbunden" : "wartet"); }
  // kurzes Blinken alle 3 s zeigt „nicht mit dem Laptop verbunden"
  if (!connected && millis() - lastBlink > 3000) { lastBlink = millis(); flash(1, 30); }

  uint8_t uid[7];
  uint8_t uidLen = 0;
  polls++;
  uint32_t t0 = millis();
  bool found = nfc.readPassiveTargetID(PN532_MIFARE_ISO14443A, uid, &uidLen, 400);
  pollMs = millis() - t0;
  if (pollMs > maxPollMs) maxPollMs = pollMs;
  if (!found) {
    if (millis() - lastSent > 1500) lastPayload = "";  // Sticker entfernt -> neuer Scan erlaubt
    return;
  }
  hits++;
  Serial.printf("Tag erkannt, UID (%d Byte):", uidLen);
  for (uint8_t k = 0; k < uidLen; k++) Serial.printf(" %02X", uid[k]);
  Serial.println();
  // Beliebige Tags: Zuerst eine NDEF-URL versuchen (nur bei NTAG/Ultralight mit 7-Byte-UID); sonst die UID melden
  String uri;
  bool haveUri = (uidLen == 7) && readNdefUri(uri);
  if (!haveUri) {
    uri = "UID:";
    for (uint8_t k = 0; k < uidLen; k++) { char h[3]; snprintf(h, sizeof h, "%02X", uid[k]); uri += h; }
    Serial.println(uidLen == 7 ? "Keine NDEF-URL lesbar (Sticker leer?) -> melde UID" : "Kein NTAG -> melde UID");
  }
  String payload = haveUri ? toPayload(uri) : uri;
  Serial.println("Sticker: " + uri);
  if (payload == lastPayload && millis() - lastSent < 4000) { lastSent = millis(); return; }  // Sticker liegt noch auf
  lastPayload = payload;
  lastSent = millis();
  if (!connected) { flash(3, 60); return; }
  scanChar->setValue((uint8_t *)payload.c_str(), payload.length());
  scanChar->notify();
  flash(1, 150);
}
