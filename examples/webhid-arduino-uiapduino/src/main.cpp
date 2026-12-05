/*
 * WebHID echo for the UIAPduino Pro Micro CH32V003 (UIAPduino HID core).
 *
 * Connect from Chrome or Edge with the WebHID API, e.g. tarosay's
 * uiap-hid-web. Data the page sends as a Feature Report comes back as EP3
 * Input Reports (8 bytes each), and a counter is sent once a second.
 * The LED on pin 2 toggles with every received message.
 */
#include <Arduino.h>
#include <WebHID.h>

// EP3 is polled every 10 ms; waiting 15 ms lets the host take each chunk.
static const uint32_t EP3_WAIT_MS = 15;
static const uint8_t LED_PIN = 2;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  WebHID.begin();
}

void loop() {
  if (WebHID.available()) {
    uint8_t buf[16];
    uint8_t len = WebHID.recv(buf, sizeof(buf));
    for (uint8_t sent = 0; sent < len;) {
      uint8_t chunk = (len - sent > 8) ? 8 : (len - sent);
      WebHID.send(buf + sent, chunk);
      sent += chunk;
      if (sent < len) {
        delay(EP3_WAIT_MS);
      }
    }
    digitalWrite(LED_PIN, !digitalRead(LED_PIN));
  }

  static uint32_t last = 0;
  static uint8_t counter = 0;
  if (millis() - last >= 1000) {
    last = millis();
    WebHID.send(counter++, 0, 0, 0, 0, 0, 0, 0);
  }
}
