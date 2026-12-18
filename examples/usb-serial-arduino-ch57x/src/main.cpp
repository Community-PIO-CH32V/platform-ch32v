#include <Arduino.h>
#include <SimpleUsbSerial.h>

void setup() {
  pinMode(LED_PIN, OUTPUT);
  SerialUSB.begin();
}

void loop() {
  static uint32_t count = 0;
  digitalWrite(LED_PIN, !digitalRead(LED_PIN));
  SerialUSB.print("Hello from the CH57x, ");
  SerialUSB.println(count++);
  delay(500);
}
