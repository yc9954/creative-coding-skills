#!/usr/bin/env bash
# Compiles ../sensor_to_serial for an Arduino Uno with the Arduino AVR core from apt (arduino-mk,
# arduino-core-avr, gcc-avr, avr-libc), runs it for 2 simulated seconds in simavr (libsimavr-dev) with a
# known voltage on A0, and checks the serial frames with check_avr_sim.py.
# Usage: run_avr_sim.sh <out.png>      Build files go to a temp dir, never into the sketch folder.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PNG="$1"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
make -s -C "$HERE/../sensor_to_serial" -f /usr/share/arduino/Arduino.mk BOARD_TAG=uno \
  ARDUINO_DIR=/usr/share/arduino OBJDIR="$TMP/build" ARDUINO_QUIET=1 >"$TMP/build.log" 2>&1 \
  || { cat "$TMP/build.log"; exit 1; }
ELF="$(ls "$TMP"/build/*.elf)"
FLASH=$(avr-size -A "$ELF" | awk '$1==".text"||$1==".data"{s+=$2} END{print s}')
echo "compiled for atmega328p: $FLASH bytes of flash (Uno has 32256 after the bootloader)"
[ "$FLASH" -lt 32256 ]
gcc -O2 -o "$TMP/sim_sensor" "$HERE/sim_sensor.c" -lsimavr -lm
"$TMP/sim_sensor" "$ELF" 2 >"$TMP/log.txt"
python3 -I "$HERE/check_avr_sim.py" "$TMP/log.txt" --png "$PNG"
