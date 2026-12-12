// Receives COBS frames of RGB bytes + CRC-8 over USB serial and shows them on a WS2812B strip with
// FastLED. Pair it with examples/led_mapping.py (which produces the byte stream). Untested on hardware.
#include <FastLED.h>
#include "framing.h"

#define DATA_PIN 6
#define NUM_LEDS 316             // 16x16 serpentine matrix + 60-LED ring, as in led_mapping.py
CRGB leds[NUM_LEDS];
uint8_t rx[NUM_LEDS * 3 + 8], dec[NUM_LEDS * 3 + 8];
size_t rxLen = 0;

void setup() {
  Serial.begin(1000000);         // 316*3 bytes at 30 fps is ~29 kB/s: well over 115200 baud's ~11.5 kB/s
  FastLED.addLeds<WS2812B, DATA_PIN, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(255);    // brightness is already limited on the computer side
}

void loop() {
  while (Serial.available()) {
    uint8_t b = Serial.read();
    if (b != 0) { if (rxLen < sizeof(rx)) rx[rxLen++] = b; continue; }
    size_t n = cobs_decode(rx, rxLen, dec);
    rxLen = 0;
    if (n != NUM_LEDS * 3 + 1 || crc8(dec, n - 1) != dec[n - 1]) continue;   // drop bad frames
    for (int i = 0; i < NUM_LEDS; i++) leds[i] = CRGB(dec[3 * i], dec[3 * i + 1], dec[3 * i + 2]);
    FastLED.show();
  }
}
