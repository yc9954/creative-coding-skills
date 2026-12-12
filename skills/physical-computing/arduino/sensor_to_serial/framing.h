// COBS framing + CRC-8 (poly 0x07, init 0) shared by the sketches. Plain C++ with no Arduino headers,
// so scripts/verify.sh compiles it on the host with g++ and checks it against scripts/pclib.py.
#pragma once
#include <stdint.h>
#include <stddef.h>

static inline uint8_t crc8(const uint8_t* d, size_t n) {
  uint8_t c = 0;
  for (size_t i = 0; i < n; i++) {
    c ^= d[i];
    for (int b = 0; b < 8; b++) c = (c & 0x80) ? (uint8_t)((c << 1) ^ 0x07) : (uint8_t)(c << 1);
  }
  return c;
}

// Encodes n bytes into out (needs n + n/254 + 2 bytes) and appends the 0x00 delimiter. Returns length.
static inline size_t cobs_encode(const uint8_t* in, size_t n, uint8_t* out) {
  size_t code_i = 0, o = 1; uint8_t code = 1; bool last_full = false;
  for (size_t i = 0; i < n; i++) {
    last_full = false;
    if (in[i] == 0) { out[code_i] = code; code_i = o++; code = 1; }
    else {
      out[o++] = in[i]; code++;
      if (code == 0xFF) { out[code_i] = code; code_i = o++; code = 1; last_full = true; }
    }
  }
  if (last_full) o--;                 // no trailing group after a full 254-byte block
  else out[code_i] = code;
  out[o++] = 0;
  return o;
}

// Decodes one frame (without its 0x00 delimiter). Returns decoded length, or 0 on a malformed frame.
static inline size_t cobs_decode(const uint8_t* in, size_t n, uint8_t* out) {
  size_t i = 0, o = 0;
  while (i < n) {
    uint8_t code = in[i];
    if (code == 0 || i + code > n) return 0;
    for (uint8_t k = 1; k < code; k++) out[o++] = in[i + k];
    i += code;
    if (code < 0xFF && i < n) out[o++] = 0;
  }
  return o;
}
