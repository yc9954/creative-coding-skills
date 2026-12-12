// Host-side test of framing.h: reads hex payloads (one per line) on stdin, prints COBS frames as hex,
// and checks decode(encode(x)) == x. Built and run by scripts/verify.sh.
#include "sensor_to_serial/framing.h"
#include <cstdio>
#include <cstring>
#include <vector>
#include <string>
#include <iostream>
int main() {
  std::string line; int bad = 0;
  while (std::getline(std::cin, line)) {
    std::vector<uint8_t> in;
    for (size_t i = 0; i + 1 < line.size(); i += 2) in.push_back((uint8_t)std::stoi(line.substr(i, 2), nullptr, 16));
    std::vector<uint8_t> enc(in.size() + in.size() / 254 + 2), dec(in.size() + 2);
    size_t n = cobs_encode(in.data(), in.size(), enc.data());
    size_t m = cobs_decode(enc.data(), n - 1, dec.data());
    if (m != in.size() || (m && memcmp(dec.data(), in.data(), m))) bad++;
    for (size_t i = 0; i < n; i++) printf("%02x", enc[i]);
    printf(" %02x\n", crc8(in.data(), in.size()));
  }
  return bad;
}
