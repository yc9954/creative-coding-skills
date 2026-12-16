#!/usr/bin/env bash
# XOD end to end with no board: xod-cli's own libraries transpile ../threshold-dimmer to C++,
# arduino-mk compiles it for an Uno (apt: arduino-mk, arduino-core-avr, gcc-avr, avr-libc), simavr
# (libsimavr-dev) runs it for 2 s with a triangle on A0, and check_xod_sim.py checks D9 PWM and D13.
# Also checks that our transpile of XOD's bundled `blink` example equals XOD's own fixture C++.
# xod-cli is installed once with `npm ci --ignore-scripts` into ${XOD_HOME:-~/.cache/creative-coding-skills/xod}.
# Usage: run_xod_sim.sh <out.png>
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PNG="$1"
XH="${XOD_HOME:-$HOME/.cache/creative-coding-skills/xod}"
if ! cmp -s "$HERE/../tool/package-lock.json" "$XH/package-lock.json" || [ ! -d "$XH/node_modules/xod-arduino" ]; then
  mkdir -p "$XH"; cp "$HERE/../tool/package.json" "$HERE/../tool/package-lock.json" "$XH/"
  (cd "$XH" && npm ci --ignore-scripts --no-audit --no-fund >/dev/null 2>&1)
fi
NM="$XH/node_modules"; WS="$NM/xod-cli/bundle/workspace"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
node "$HERE/../tool/transpile.js" "$NM" "$WS" "$WS/blink" "$TMP/blink.cpp" >/dev/null
if diff -q <(sed 's/[[:space:]]*$//' "$WS/blink/__fixtures__/arduino.cpp") <(sed 's/[[:space:]]*$//' "$TMP/blink.cpp") >/dev/null; then
  echo "OK   transpile of XOD's blink example equals XOD's own fixture C++ ($(wc -l <"$TMP/blink.cpp") lines)"
else echo "FAIL blink transpile differs from XOD's fixture"; exit 1; fi
mkdir -p "$TMP/sk"
node "$HERE/../tool/transpile.js" "$NM" "$WS" "$HERE/../threshold-dimmer" "$TMP/sk/threshold_dimmer.cpp" >/dev/null
make -s -C "$TMP/sk" -f /usr/share/arduino/Arduino.mk BOARD_TAG=uno ARDUINO_DIR=/usr/share/arduino \
  OBJDIR="$TMP/build" ARDUINO_QUIET=1 >"$TMP/build.log" 2>&1 || { cat "$TMP/build.log"; exit 1; }
ELF="$(ls "$TMP"/build/*.elf)"
FLASH=$(avr-size -A "$ELF" | awk '$1==".text"||$1==".data"{s+=$2} END{print s}')
echo "OK   threshold-dimmer transpiled and compiled for atmega328p: $FLASH bytes of flash (Uno: 32256)"
[ "$FLASH" -lt 32256 ]
gcc -O2 -o "$TMP/sim_xod" "$HERE/sim_xod.c" -lsimavr -lm
"$TMP/sim_xod" "$ELF" 2 >"$TMP/log.txt" 2>"$TMP/sim.err"
python3 -I "$HERE/check_xod_sim.py" "$TMP/log.txt" --png "$PNG"
