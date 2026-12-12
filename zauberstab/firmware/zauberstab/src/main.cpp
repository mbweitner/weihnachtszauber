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
#define BATTERIE_UUID "6e400003-b5a3-f393-e0a9-e50e24dcca9e"  // Akkuspannung in mV (2 Byte, little endian), 0xFFFF = nicht gemessen

// Akkustand: Spannungsteiler 2 x 100 kΩ von B+ (TP4056) nach GND, Mitte an GPIO4, dazu 100 nF von GPIO4 nach GND.
// Erst auf 1 setzen, wenn der Teiler eingelötet ist; sonst meldet der Stab „unbekannt".
#define AKKU_MESSEN 0
#define PIN_AKKU 4
#define AKKU_TEILER 2.0f

Adafruit_PN532 nfc(PIN_PN532_IRQ, PIN_PN532_RST, &Wire);
BLECharacteristic *scanChar;
BLECharacteristic *akkuChar;
volatile bool connected = false;

uint16_t akkuMv() {
#if AKKU_MESSEN
  uint32_t sum = 0;
  for (int i = 0; i < 16; i++) { sum += analogReadMilliVolts(PIN_AKKU); delay(2); }
  return (uint16_t)(sum / 16 * AKKU_TEILER);
#else
  return 0xFFFF;
#endif
}

void meldeAkku() {
  uint16_t mv = akkuMv();
  uint8_t v[2] = {(uint8_t)(mv & 0xFF), (uint8_t)(mv >> 8)};
  akkuChar->setValue(v, 2);
  if (connected) akkuChar->notify();
}

void flash(int n = 1, int ms = 80) {
  if (PIN_STATUS_LED < 0) return;
  for (int i = 0; i < n; i++) { digitalWrite(PIN_STATUS_LED, LOW); delay(ms); digitalWrite(PIN_STATUS_LED, HIGH); delay(ms); }
}

class ServerCb : public BLEServerCallbacks {
  void onConnect(BLEServer *) override { connected = true; }
  void onDisconnect(BLEServer *) override { connected = false; BLEDevice::startAdvertising(); }
};

// ---- PN532 direkt über I2C (ohne Adafruit-Abfrage des Bereit-Bytes) ----
// Die Adafruit-Bibliothek fragt den PN532 per I2C ständig, ob er fertig ist. Der PN532 hält dabei die Taktleitung fest,
// der ESP32-C3 gibt auf (Fehler 263) und jeder Suchlauf läuft 4 s ins Leere. Deshalb warten wir hier auf die IRQ-Leitung
// (geht auf LOW, wenn der PN532 eine Antwort hat) und lesen erst dann.
#define PN532_ADDR 0x24
uint32_t errAck = 0, errResp = 0, errRead = 0;

bool pnWait(uint16_t ms) {
  uint32_t t = millis();
  while (digitalRead(PIN_PN532_IRQ) != LOW) {
    if (millis() - t > ms) return false;
    delay(1);
  }
  return true;
}

bool pnRead(uint8_t *buf, uint8_t n) {
  if (Wire.requestFrom((uint8_t)PN532_ADDR, (uint8_t)(n + 1)) != n + 1) return false;
  Wire.read();  // Statusbyte
  for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

// cmd = Befehlsbyte + Parameter (ohne D4). Antwort (Rahmen ab Präambel) landet in resp.
bool pnCmd(const uint8_t *cmd, uint8_t cmdLen, uint8_t *resp, uint8_t respLen, uint16_t waitMs) {
  uint8_t len = cmdLen + 1;  // + TFI
  uint8_t sum = 0xD4;
  Wire.beginTransmission(PN532_ADDR);
  Wire.write((uint8_t)0x00); Wire.write((uint8_t)0x00); Wire.write((uint8_t)0xFF);
  Wire.write(len); Wire.write((uint8_t)(~len + 1));
  Wire.write((uint8_t)0xD4);
  for (uint8_t i = 0; i < cmdLen; i++) { Wire.write(cmd[i]); sum += cmd[i]; }
  Wire.write((uint8_t)(~sum + 1)); Wire.write((uint8_t)0x00);
  if (Wire.endTransmission() != 0) { errAck++; return false; }
  uint8_t ack[6];
  static const uint8_t okAck[6] = {0x00, 0x00, 0xFF, 0x00, 0xFF, 0x00};
  if (!pnWait(50) || !pnRead(ack, 6) || memcmp(ack, okAck, 6) != 0) { errAck++; return false; }
  if (!pnWait(waitMs)) { errResp++; return false; }
  if (!pnRead(resp, respLen)) { errRead++; return false; }
  return true;
}

// 16 Byte (4 Seiten) ab "page" eines NTAG lesen
bool readPages(uint8_t page, uint8_t out[16]) {
  const uint8_t cmd[] = {0x40, 0x01, 0x30, page};  // InDataExchange, Tag 1, READ
  uint8_t r[26];
  if (!pnCmd(cmd, sizeof cmd, r, sizeof r, 100)) return false;
  if (r[5] != 0xD5 || r[6] != 0x41 || r[7] != 0x00) return false;
  memcpy(out, r + 8, 16);
  return true;
}

// Sucht einen Tag; true + UID, wenn einer da ist.
bool findTag(uint8_t *uid, uint8_t *uidLen) {
  const uint8_t cmd[] = {0x4A, 0x01, 0x00};  // InListPassiveTarget, 1 Tag, 106 kbps Typ A
  uint8_t r[26];
  if (!pnCmd(cmd, sizeof cmd, r, sizeof r, 300)) return false;
  if (r[5] != 0xD5 || r[6] != 0x4B || r[7] != 1) return false;
  uint8_t n = r[12];
  if (n == 0 || n > 7) return false;
  memcpy(uid, r + 13, n);
  *uidLen = n;
  return true;
}

// NDEF-URI-Präfixe laut NFC-Forum
static const char *PREFIX[] = {"", "http://www.", "https://www.", "http://", "https://"};

// Liest die erste NDEF-URI eines NTAG (ab Seite 4). Gibt true zurück, wenn eine URI gefunden wurde.
bool readNdefUri(String &out) {
  uint8_t buf[128];
  int have = 0;
  for (int page = 4; page < 4 + 32 && have < (int)sizeof(buf); page += 4) {
    if (!readPages(page, buf + have)) return false;
    have += 16;
    if (buf[0] == 0x03) {  // Länge des NDEF-TLV bekannt -> genug gelesen?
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
  Wire.setTimeOut(300);               // der PN532 hält die Taktleitung beim Rechnen fest (Clock-Stretching)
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
  { const uint8_t cfg[] = {0x32, 0x05, 0xFF, 0x01, 0x01};  // RFConfiguration: MaxRetries (ATR, PSL, Passive) -> Passive nur 1 Versuch
    uint8_t r[16]; pnCmd(cfg, sizeof cfg, r, sizeof r, 100); }

  BLEDevice::init("Zauberstab");
  BLEDevice::setMTU(185);
  BLEServer *srv = BLEDevice::createServer();
  srv->setCallbacks(new ServerCb());
  BLEService *svc = srv->createService(SERVICE_UUID);
  scanChar = svc->createCharacteristic(SCAN_UUID, BLECharacteristic::PROPERTY_NOTIFY | BLECharacteristic::PROPERTY_READ);
  scanChar->addDescriptor(new BLE2902());
  akkuChar = svc->createCharacteristic(BATTERIE_UUID, BLECharacteristic::PROPERTY_NOTIFY | BLECharacteristic::PROPERTY_READ);
  akkuChar->addDescriptor(new BLE2902());
  meldeAkku();
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
  flash(2);
  Serial.printf("Zauberstab bereit (PN532 Firmware %d.%d)\n", (int)((ver >> 16) & 0xFF), (int)((ver >> 8) & 0xFF));
}

String lastKey;
uint32_t lastSeen = 0, lastBlink = 0;

uint32_t lastBeat = 0, polls = 0, hits = 0, pollMs = 0, maxPollMs = 0;
uint32_t lastAkku = 0;
void loop() {
  if (millis() - lastAkku > 30000) { lastAkku = millis(); meldeAkku(); }
  if (millis() - lastBeat > 5000) { lastBeat = millis(); Serial.printf("läuft (Firmware v7, %lu s, Suchläufe: %lu, Tags: %lu, letzter Lauf %lu ms, längster %lu ms, Fehler ACK/Antwort/Lesen: %lu/%lu/%lu, IRQ %d), BLE %s\n", (unsigned long)(millis() / 1000), (unsigned long)polls, (unsigned long)hits, (unsigned long)pollMs, (unsigned long)maxPollMs, (unsigned long)errAck, (unsigned long)errResp, (unsigned long)errRead, digitalRead(PIN_PN532_IRQ), connected ? "verbunden" : "wartet"); }
  // kurzes Blinken alle 3 s zeigt „nicht mit dem Laptop verbunden"
  if (!connected && millis() - lastBlink > 3000) { lastBlink = millis(); flash(1, 30); }

  uint8_t uid[7];
  uint8_t uidLen = 0;
  polls++;
  uint32_t t0 = millis();
  bool found = findTag(uid, &uidLen);
  pollMs = millis() - t0;
  if (pollMs > maxPollMs) maxPollMs = pollMs;
  if (!found) return;
  hits++;
  String key;
  for (uint8_t k = 0; k < uidLen; k++) { char h[3]; snprintf(h, sizeof h, "%02X", uid[k]); key += h; }
  // Derselbe Tag liegt noch auf (zuletzt vor weniger als 1 s gesehen): nicht erneut melden
  bool same = (key == lastKey) && (millis() - lastSeen < 1000);
  lastSeen = millis();
  if (same) return;
  lastKey = key;
  Serial.println("Tag erkannt, UID: " + key);
  // Beliebige Tags: Zuerst eine NDEF-URL versuchen (nur NTAG/Ultralight mit 7-Byte-UID, bis zu 3 Versuche); sonst die UID melden
  String uri;
  bool haveUri = false;
  if (uidLen == 7) for (int tries = 0; tries < 3 && !haveUri; tries++) { if (tries) delay(30); haveUri = readNdefUri(uri); }
  if (!haveUri) {
    uri = "UID:" + key;
    Serial.println(uidLen == 7 ? "Keine NDEF-URL lesbar (Sticker leer?) -> melde UID" : "Kein NTAG -> melde UID");
  }
  String payload = haveUri ? toPayload(uri) : uri;
  Serial.println("Sticker: " + uri);
  if (!connected) { flash(3, 60); return; }
  scanChar->setValue((uint8_t *)payload.c_str(), payload.length());
  scanChar->notify();
  flash(1, 150);
}
