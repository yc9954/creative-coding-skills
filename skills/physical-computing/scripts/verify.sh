#!/usr/bin/env bash
# Runs every physical-computing example without hardware: protocol round trips over UDP loopback,
# byte-layout checks, host-compiled Arduino framing, browser decoder parity, PNG renders, the Puck.js
# beacon under an Espruino stand-in, Phidgets/libgpiod self-tests, gpiozero devices on its MockFactory, SMPTE LTC/MTC timecode
# (cross-checked against libltc when libltc-dev is installed), and (when gcc-avr, arduino-mk and libsimavr-dev
# are installed) sensor_to_serial.ino compiled for an Uno and run in simavr with its serial frames checked, and an
# XOD patch transpiled with xod-cli's libraries, compiled and run the same way (D9 PWM and D13 checked).
# Usage: bash scripts/verify.sh [outdir]   (default <repo>/gallery/physical-computing)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/physical-computing}"; mkdir -p "$OUT"
cd "$HERE"
python3 -c 'import pythonosc, mido' 2>/dev/null || { echo "need: pip install python-osc mido"; exit 1; }
for e in osc_loopback dmx_packets serial_framing; do echo "== $e"; python3 "examples/$e.py"; done
echo "== midi_file"; python3 examples/midi_file.py --out "$OUT/cue.mid"
echo "== serial_reader (selftest)"; python3 examples/serial_reader.py --selftest
if command -v g++ >/dev/null; then echo "== arduino_framing_check"; python3 examples/arduino_framing_check.py
else echo "SKIPPED arduino_framing_check (no g++)"; fi
echo "== web/webserial.html decoder vs pclib"
python3 - > /tmp/pc_frames.json <<'PY'
import json, random, sys; sys.path.insert(0, 'scripts'); from pclib import cobs_encode, crc8
r = random.Random(5); ps = [bytes(r.choice([0, r.randrange(1, 256)]) for _ in range(r.randrange(0, 400))) for _ in range(200)]
print(json.dumps([[list(cobs_encode(p)[:-1]), list(p), crc8(p)] for p in ps]))
PY
node -e "
const fs=require('fs'); const src=fs.readFileSync('web/webserial.html','utf8').match(/<script>([\s\S]*)<\/script>/)[1];
const fns=src.slice(0, src.indexOf('let value')); const {cobsDecode, crc8}=new Function(fns+'; return {cobsDecode, crc8};')();
const cases=JSON.parse(fs.readFileSync('/tmp/pc_frames.json','utf8')); let bad=0;
for (const [enc, raw, c] of cases) { const d=cobsDecode(enc); if (!d || d.join()!==raw.join() || crc8(raw)!==c) bad++; }
console.log(cases.length+' frames, '+bad+' mismatches'); if (bad) process.exit(1);
new (Object.getPrototypeOf(async function(){}).constructor)(src); console.log('webserial.html script parses');"
for e in led_mapping sensor_smoothing; do
  echo "== $e"; python3 "examples/$e.py" --out "$OUT/$e.png"; python3 "$ROOT/scripts/check_image.py" "$OUT/$e.png"
done
echo "== puck_adverts (Puck.js beacon script run against an Espruino stand-in, adverts decoded)"
python3 examples/puck_adverts.py --selftest --out "$OUT/puck_beacon_sim.png"; python3 "$ROOT/scripts/check_image.py" "$OUT/puck_beacon_sim.png"
echo "== phidgets_to_osc (selftest; no Phidget attached here)"; python3 examples/phidgets_to_osc.py --selftest
echo "== gpiod_button_led (selftest; no GPIO chip here)"; python3 examples/gpiod_button_led.py --selftest
echo "== gpiozero_mock_rig (gpiozero devices on its MockFactory: pulse, button, HC-SR04 -> source chain, servo)"
if python3 -c 'import gpiozero' 2>/dev/null; then
  python3 examples/gpiozero_mock_rig.py --out "$OUT/gpiozero_mock_rig.png"; python3 "$ROOT/scripts/check_image.py" "$OUT/gpiozero_mock_rig.png"
else echo "SKIPPED gpiozero_mock_rig (pip install gpiozero)"; fi
echo "== timecode_sync (SMPTE LTC encode/decode, drop-frame, MTC quarter frames; libltc cross-checks when libltc-dev + gcc are present)"
python3 examples/timecode_sync.py --out "$OUT/timecode_sync.png"; python3 "$ROOT/scripts/check_image.py" "$OUT/timecode_sync.png"
echo "== teensy_audio_sim (Teensy Audio Library style 128-sample block engine: cords, fan-out/fan-in, AudioMemory sizing, sketch export)"
python3 examples/teensy_audio/teensy_audio_sim.py --selftest --out "$OUT/teensy_audio_patch.png"; python3 "$ROOT/scripts/check_image.py" "$OUT/teensy_audio_patch.png"
echo "== makey_style (Makey Makey style high-resistance inputs: moving-window average, settings.h thresholds, 18-key map, mouse ramp)"
python3 examples/makey_style/makeymodel.py --selftest --out "$OUT/makey_touch_keys.png" | tee /tmp/pc_makey.log
grep -q '^14/14 checks passed' /tmp/pc_makey.log; python3 "$ROOT/scripts/check_image.py" "$OUT/makey_touch_keys.png"
echo "SKIPPED Puck.js, Phidgets and BeagleBone hardware runs (no BLE adapter, Phidget or GPIO chip here)"
echo "== sensor_to_serial.ino on a simulated Uno (avr-gcc + Arduino core + simavr; frames checked)"
if command -v avr-gcc >/dev/null && [ -f /usr/share/arduino/Arduino.mk ] && [ -f /usr/include/simavr/sim_avr.h ]; then
  arduino/sim/run_avr_sim.sh "$OUT/avr_sim_sensor.png" 2>&1 | grep -v "^stopped at cycle"
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$ROOT/scripts/check_image.py" "$OUT/avr_sim_sensor.png"
else echo "SKIPPED simulated Uno run (apt-get install gcc-avr avr-libc arduino-core-avr arduino-mk libsimavr-dev)"; fi
echo "== XOD patch -> C++ (xod-cli libraries) -> Uno firmware -> simavr (D9 PWM and D13 checked)"
if command -v avr-gcc >/dev/null && command -v node >/dev/null && command -v npm >/dev/null && [ -f /usr/share/arduino/Arduino.mk ] && [ -f /usr/include/simavr/sim_avr.h ]; then
  xod/sim/run_xod_sim.sh "$OUT/xod_threshold_dimmer.png"
  python3 "$ROOT/scripts/check_image.py" "$OUT/xod_threshold_dimmer.png"
else echo "SKIPPED XOD run (needs node/npm plus the simulated-Uno packages above)"; fi
echo "SKIPPED uploading to a real board, serial_to_leds.ino (FastLED is not packaged in apt here) and real serial ports"
echo "verify: ALL PASSED"
