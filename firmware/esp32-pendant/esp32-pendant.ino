// CheckBack demo pendant for an ESP32 dev board.
//
// The board plays Arthur's personal alarm in the live demo, like the /pendant phone page:
//   LED on        = connected (alarm is online)
//   LED blinking  = restarting
//   LED off       = no network (stuck after the outage)
//   short press   = SOS / TEST  (sends a test signal to CheckBack)
//   hold 2 s      = restart the pendant (power-cycle; back online after ~5 s unless it's "broken")
//
// Wiring: a push button between BUTTON_PIN and GND (internal pull-up), and the on-board LED.
// The laptop runs `.\start-demo.ps1 -Phones`; put its address in secrets.h (copy secrets.example.h).
// Board: "ESP32 Dev Module" in the Arduino IDE with the esp32 core (WiFi.h and HTTPClient.h are built in).
// Not compiled on the authoring machine (no Arduino toolchain there): compile once before the demo.

#include <WiFi.h>
#include <HTTPClient.h>
#include "secrets.h"  // WIFI_SSID, WIFI_PASSWORD, CHECKBACK_BASE (e.g. "http://192.168.1.20:8000")

const char* DEVICE_ID = "D102";   // Arthur's pendant in the demo scenario
const int BUTTON_PIN = 4;         // button to GND
const int LED_PIN = 2;            // on-board LED on most ESP32 dev boards
const unsigned long POLL_MS = 1000;
const unsigned long HOLD_MS = 2000;

bool online = false;
bool restarting = false;
unsigned long lastPoll = 0;
unsigned long pressedAt = 0;
bool wasPressed = false;
bool holdSent = false;

String url(const char* path) {
  return String(CHECKBACK_BASE) + "/api/twin/" + DEVICE_ID + path;
}

int post(const char* path, const char* body) {
  HTTPClient http;
  http.begin(url(path));
  http.addHeader("Content-Type", "application/json");
  int code = http.POST(body);
  http.end();
  return code;
}

void claim() {
  // Tell CheckBack a real device now plays this pendant (the simulation stops driving it).
  int code = post("/claim", "{\"role\":\"pendant\",\"on\":true}");
  Serial.printf("claim -> %d\n", code);
}

void poll() {
  HTTPClient http;
  http.begin(url(""));
  int code = http.GET();
  if (code == 200) {
    String body = http.getString();
    online = body.indexOf("\"online\":true") >= 0;
    restarting = body.indexOf("\"restarting\":true") >= 0;
  }
  http.end();
}

void blinkTimes(int n) {
  for (int i = 0; i < n; i++) {
    digitalWrite(LED_PIN, HIGH); delay(80);
    digitalWrite(LED_PIN, LOW); delay(80);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.printf("\nconnected, IP %s\n", WiFi.localIP().toString().c_str());
  claim();
}

void loop() {
  unsigned long now = millis();

  if (WiFi.status() == WL_CONNECTED && now - lastPoll >= POLL_MS) {
    lastPoll = now;
    poll();
  }

  // LED shows the pendant's network state.
  if (restarting) digitalWrite(LED_PIN, (now / 250) % 2);
  else digitalWrite(LED_PIN, online ? HIGH : LOW);

  // Button: short press = test, hold = restart.
  bool pressed = digitalRead(BUTTON_PIN) == LOW;
  if (pressed && !wasPressed) {
    pressedAt = now;
    holdSent = false;
  }
  if (pressed && !holdSent && now - pressedAt >= HOLD_MS) {
    holdSent = true;
    int code = post("/restart", "{}");
    Serial.printf("restart -> %d\n", code);
  }
  if (!pressed && wasPressed && !holdSent && now - pressedAt > 40) {
    int code = post("/test", "{}");
    Serial.printf("test -> %d (%s)\n", code, online ? "sent" : "no network yet");
    blinkTimes(online ? 3 : 1);
  }
  wasPressed = pressed;
  delay(10);
}
