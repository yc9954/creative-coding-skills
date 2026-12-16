// Reads an analog sensor (pot, LDR, FSR, IR distance) at 100 Hz, smooths it with an EMA and sends
// COBS frames [seq, value_hi, value_lo, crc8] over USB serial. examples/serial_reader.py
// (or web/webserial.html) decodes them. Runs on a simulated Uno in ../sim (simavr, frames checked);
// untested on a real board.
#include "framing.h"

const int SENSOR_PIN = A0;
const float ALPHA = 0.2f;          // EMA weight: lower = smoother but laggier
float smoothed = 0;
uint8_t seq = 0;
unsigned long nextAt = 0;

void setup() {
  Serial.begin(115200);
  smoothed = analogRead(SENSOR_PIN);
}

void loop() {
  if (millis() < nextAt) return;
  nextAt = millis() + 10;          // 100 Hz
  smoothed += ALPHA * (analogRead(SENSOR_PIN) - smoothed);
  uint16_t v = (uint16_t)(smoothed + 0.5f);
  uint8_t payload[4] = { seq++, (uint8_t)(v >> 8), (uint8_t)(v & 0xFF), 0 };
  payload[3] = crc8(payload, 3);
  uint8_t frame[8];
  size_t n = cobs_encode(payload, 4, frame);
  Serial.write(frame, n);
}
