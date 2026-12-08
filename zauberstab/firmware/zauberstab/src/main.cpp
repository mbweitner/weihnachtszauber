// Weihnachtszauber – Zauberstab
// Liest NFC-Sticker (NTAG213/215/216 mit NDEF-URL .../t/<Token>) mit einem PN532 und meldet den Token
// per Bluetooth LE an die Brücke auf dem Laptop. Die Brücke meldet das Ergebnis zurück (LED + Vibration).
//
// BLE: Gerätename "Zauberstab"
//   Service  6e400001-b5a3-f393-e0a9-e50e24dcca9e
//   SCAN     6e400002-…  (Notify)  Inhalt des Stickers, UTF-8, höchstens 20 Zeichen (der Token hat 16)
//   FEEDBACK 6e400003-…  (Write)   1 Byte: 0 ok, 1 unbekannt, 2 leer, 3 gesperrt, 4 stumm, 5 Fehler
#include <Adafruit_NeoPixel.h>
#include <Adafruit_PN532.h>
#include <Arduino.h>
#include <NimBLEDevice.h>
#include <Wire.h>

// ---- Anschlüsse (ESP32-C3 SuperMini) ----
#define PIN_SDA 6
#define PIN_SCL 7
#define PIN_PN532_IRQ 10
#define PIN_PN532_RST 5    // nur ein freier Pin, der Adafruit-Treiber schaltet ihn; muss nicht verdrahtet sein
#define PIN_LED 3          // Datenleitung der WS2812-LED
#define PIN_VIBRATION 4    // Basis des Transistors für den Vibrationsmotor (optional)
#define LED_COUNT 1
#define HELLIGKEIT 80      // 0..255

#define SERVICE_UUID "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define SCAN_UUID "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
#define FEEDBACK_UUID "6e400003-b5a3-f393-e0a9-e50e24dcca9e"

Adafruit_PN532 nfc(PIN_PN532_IRQ, PIN_PN532_RST, &Wire);
Adafruit_NeoPixel led(LED_COUNT, PIN_LED, NEO_GRB + NEO_KHZ800);
NimBLECharacteristic *scanChar;
volatile bool connected = false;
volatile int pendingFeedback = -1;

enum Farbe : uint32_t {
  AUS = 0x000000, BLAU = 0x0000FF, GRUEN = 0x00FF00, GELB = 0xFFB000, ROT = 0xFF0000, LILA = 0x8000FF, WEISS = 0xFFFFFF
};

void setLed(uint32_t c) { led.setPixelColor(0, c); led.show(); }
void vibrate(int ms) { digitalWrite(PIN_VIBRATION, HIGH); delay(ms); digitalWrite(PIN_VIBRATION, LOW); }
void blink(uint32_t c, int n, int ms = 120) {
  for (int i = 0; i < n; i++) { setLed(c); delay(ms); setLed(AUS); delay(ms); }
}

// Rückmeldung der Brücke anzeigen
void showFeedback(int code) {
  switch (code) {
    case 0: setLed(GRUEN); vibrate(120); delay(700); break;          // Zettel läuft
    case 1: blink(ROT, 2); vibrate(60); break;                       // unbekannter Sticker
    case 2: blink(GELB, 2); break;                                   // Sticker noch ohne Zettel
    case 3: blink(LILA, 3); break;                                   // noch gesperrt
    case 4: blink(BLAU, 2); break;                                   // Lautsprecher stumm
    default: blink(ROT, 4, 80); break;                               // Fehler (Server/Player)
  }
  setLed(AUS);
}

class ServerCb : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer *) override { connected = true; }
  void onDisconnect(NimBLEServer *s) override { connected = false; NimBLEDevice::startAdvertising(); }
};
class FeedbackCb : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic *c) override {
    std::string v = c->getValue();
    if (!v.empty()) pendingFeedback = (uint8_t)v[0];
  }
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
  pinMode(PIN_VIBRATION, OUTPUT);
  digitalWrite(PIN_VIBRATION, LOW);
  led.begin(); led.setBrightness(HELLIGKEIT); setLed(AUS);

  Wire.begin(PIN_SDA, PIN_SCL);
  nfc.begin();
  uint32_t ver = nfc.getFirmwareVersion();
  if (!ver) {
    Serial.println("PN532 nicht gefunden – Kabel und DIP-Schalter (I2C) prüfen");
    while (true) blink(ROT, 1, 300);
  }
  nfc.SAMConfig();
  nfc.setPassiveActivationRetries(0x10);  // kurze Suche, damit die Schleife schnell bleibt

  NimBLEDevice::init("Zauberstab");
  NimBLEDevice::setMTU(185);
  NimBLEServer *srv = NimBLEDevice::createServer();
  srv->setCallbacks(new ServerCb());
  NimBLEService *svc = srv->createService(SERVICE_UUID);
  scanChar = svc->createCharacteristic(SCAN_UUID, NIMBLE_PROPERTY::NOTIFY | NIMBLE_PROPERTY::READ);
  NimBLECharacteristic *fb = svc->createCharacteristic(FEEDBACK_UUID, NIMBLE_PROPERTY::WRITE | NIMBLE_PROPERTY::WRITE_NR);
  fb->setCallbacks(new FeedbackCb());
  svc->start();
  NimBLEAdvertising *adv = NimBLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->setScanResponse(true);
  adv->start();
  blink(BLAU, 1, 200);
  Serial.println("Zauberstab bereit");
}

String lastPayload;
uint32_t lastSent = 0, lastBlink = 0;

void loop() {
  if (pendingFeedback >= 0) { int c = pendingFeedback; pendingFeedback = -1; showFeedback(c); }

  // Ruhezustand: kurzes Blinken zeigt „nicht mit dem Laptop verbunden"
  if (!connected && millis() - lastBlink > 3000) { lastBlink = millis(); setLed(0x100000); delay(30); setLed(AUS); }

  uint8_t uid[7];
  uint8_t uidLen = 0;
  if (!nfc.readPassiveTargetID(PN532_MIFARE_ISO14443A, uid, &uidLen, 150)) {
    if (millis() - lastSent > 1500) lastPayload = "";  // Sticker entfernt -> neuer Scan erlaubt
    return;
  }
  if (uidLen != 7) {  // NTAG/Ultralight haben eine 7-Byte-UID; 4 Byte = MIFARE Classic (nicht unterstützt)
    Serial.println("Kein NTAG (MIFARE Classic?)");
    blink(LILA, 1, 400);
    return;
  }
  String uri;
  if (!readNdefUri(uri)) { Serial.println("Keine NDEF-URL"); blink(GELB, 1, 300); return; }
  String payload = toPayload(uri);
  Serial.println("Sticker: " + uri);
  if (payload == lastPayload && millis() - lastSent < 4000) { lastSent = millis(); return; }  // Sticker liegt noch auf
  lastPayload = payload;
  lastSent = millis();
  if (!connected) { blink(ROT, 1, 300); return; }
  setLed(WEISS);
  scanChar->setValue((uint8_t *)payload.c_str(), payload.length());
  scanChar->notify();
}
