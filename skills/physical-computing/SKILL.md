---
name: physical-computing
description: Connects creative code to the physical world for installations and shows. Arduino, Teensy, ESP32 and Raspberry Pi sensors and outputs, serial framing (COBS, SLIP, CRC), OSC, MIDI and MIDI files, SMPTE LTC and MIDI timecode for show sync, DMX lighting over Art-Net and sACN (E1.31), addressable LED strips and matrices with FastLED, LED pixel mapping and power budgets, sensor smoothing (EMA, 1-euro filter, hysteresis), Web Serial and WebMIDI in the browser, and running an installation for weeks (systemd autostart, watchdog, kiosk); testing Arduino firmware and XOD visual patches with no board (simavr); planning Teensy Audio Library patches (128-sample blocks, AudioConnection rules, sizing AudioMemory) in a host simulator that also writes the Arduino sketch; Makey Makey style touch-to-key boards (high-resistance inputs, moving-window averaging, the 18-key map and settings.h thresholds). Use when the user mentions Arduino, Teensy, Teensy Audio, AudioMemory, XOD, Makey Makey, banana piano, conductive touch, sensor, LED strip, NeoPixel, WS2812, DMX, lighting console, Art-Net, sACN, OSC, MIDI controller, serial port, Raspberry Pi installation, show control, timecode, SMPTE LTC, MIDI timecode (MTC), or Korean terms like 피지컬 컴퓨팅, 아두이노, 라즈베리파이, 센서, LED, 조명, DMX, 인터랙티브 설치, OSC, 미디, 타임코드.
---

# Physical computing

Use this skill when a sketch has to read sensors, drive LEDs, lights or motors, or talk to other show
software. For webcam/body tracking use the computer-vision-input skill; for sound use sound-and-livecoding;
for projectors use projection-mapping; for pen plotters use plotter-svg.

## Quick start
```bash
pip install python-osc mido          # cross-checks in the examples; pclib.py itself needs only the stdlib
bash scripts/verify.sh               # runs every example, writes PNGs to gallery/physical-computing
```
`scripts/pclib.py` is a single dependency-free module: OSC encode/parse/pattern match, ArtDmx, sACN,
COBS, SLIP, CRC-8, Standard MIDI File writer, EMA / 1-euro / hysteresis, serpentine and ring LED maps,
gamma table, power budget. Copy it into a project as is.

## Workflow
1. **Draw the signal chain** before coding: sensor → microcontroller → (serial/USB/Wi-Fi) → computer
   app → (OSC/MIDI/DMX/serial) → outputs. Name each link's protocol, rate and who is master clock.
2. **Pick the link** for each hop:
   | Hop | Use | Why |
   |---|---|---|
   | microcontroller ↔ computer | USB serial with COBS frames + CRC-8 | resyncs after glitches, cheap, checksummed |
   | app ↔ app (TouchDesigner, Max, Unity, p5 via bridge) | OSC over UDP | typed, human-readable addresses, every tool speaks it |
   | controller hardware | MIDI (USB-MIDI) | knobs and faders with no code |
   | stage lighting | sACN (or Art-Net) to a DMX node | what lighting consoles and nodes speak |
   | LEDs from a computer | serial frames to a Teensy/ESP32, or Art-Net/sACN to an ESP32 running WLED | |
3. **Smooth and gate inputs** on the side that knows the rate: EMA for steady signals, 1-euro when you
   need both low jitter at rest and low lag in motion, hysteresis (two thresholds) for any on/off trigger.
4. **Map outputs in canvas space**: keep a table from each LED/fixture to (x, y) in the sketch's canvas
   and sample the canvas there (`examples/led_mapping.py`), so the same visual drives screen, LEDs and lights.
5. **Budget power and bandwidth** before buying parts: `pclib.power_budget` with the datasheet's current,
   and bytes × fps × 10 bits per byte under the serial baud rate.
6. **Make it run unattended**: systemd service with restart and watchdog (`pi/installation.service`),
   idle state on lost input, logs. See references/installation-ops.md.

## Core patterns
- **OSC**: `osc_message('/plate/3/fill', 0.75)` → `sendto` UDP; parse with `osc_parse`. Send state at a
  steady rate rather than one-shot toggles, so a dropped UDP packet doesn't matter.
- **DMX**: build a 512-byte universe from your fixture table, then `artdmx(port_address, dmx)` to UDP 6454
  or `sacn(universe, dmx)` to UDP 5568 at `sacn_multicast(universe)`. Resend continuously.
- **Serial**: on the board, `framing.h` (`arduino/*/framing.h`, plain C++, host-tested) encodes
  `[seq, data..., crc8]` with COBS; on the computer `examples/serial_reader.py` decodes and forwards OSC.
- **LEDs**: compute colours on the computer, apply gamma and a brightness limit, send RGB bytes;
  `arduino/serial_to_leds` shows them with FastLED.
- **Test a sketch with no board**: Ubuntu's `gcc-avr`, `avr-libc`, `arduino-core-avr` and `arduino-mk` compile
  a .ino with `make -f /usr/share/arduino/Arduino.mk BOARD_TAG=uno ARDUINO_DIR=/usr/share/arduino OBJDIR=...`;
  `libsimavr-dev` runs the .elf as an ATmega328P in a C program. Feed A0 by answering the ADC's
  `ADC_IRQ_OUT_TRIGGER` with millivolts on `ADC_IRQ_ADC0`, and log `UART_IRQ_OUTPUT` bytes with `avr->cycle`
  for exact timing (clear `AVR_UART_FLAG_STDIO` or simavr echoes them). Set `avr->avcc`/`aref` to 5000.
  simavr scales readings by 1023/Vref, one count under a real chip's 1024/Vref near the top of the range.
- **XOD** (visual dataflow for Arduino): a project is a folder with `project.xod` and `main/patch.xodp`
  (JSON: nodes with a `type` like `xod/gpio/analog-read`, pin values in `boundLiterals` keyed by the library
  patch's terminal ids, and `links` from an output pin to an input pin). `xod/threshold-dimmer/` is a small one.
  `xod/tool/transpile.js` runs xod-cli's own libraries (`npm ci --ignore-scripts` in `xod/tool`) to get a
  plain Arduino .cpp, which arduino-mk compiles; `xod/sim/run_xod_sim.sh out.png` does all of it and runs the
  firmware in simavr. Look up terminal ids in `node_modules/xod-cli/bundle/workspace/__lib__/xod/<lib>/<patch>/patch.xodp`
  (for `greater`, IN1 is the left terminal `rJg00Nhe-`).
- **MIDI files** for cue tracks: `smf_format0(events)`; read/write real ports with mido + python-rtmidi.
- **Browser**: `web/webserial.html` reads the same COBS frames with Web Serial and maps a MIDI CC with
  WebMIDI (secure context and a click required; limited browser support).

- **Puck.js beacon**: `puck/sensor_beacon.js` packs sensors into BLE manufacturer data (Espruino ID
  0x0590); `examples/puck_adverts.py --scan` reads it with bleak and sends OSC. No pairing, many listeners.
- **Phidgets**: `examples/phidgets_to_osc.py` reads a VINT hub-port sensor as `VoltageRatioInput`, smooths
  it and sends OSC. Set data interval and change trigger in the attach handler.
- **SBC GPIO** (BeagleBone, Raspberry Pi): `examples/gpiod_button_led.py` uses libgpiod v2 edge events
  (kernel timestamps, debounce) for a button, drives an LED and sends OSC. Find lines with `gpioinfo`.
- **Raspberry Pi with gpiozero**: `examples/gpiozero_mock_rig.py` builds a small piece from gpiozero devices
  (breathing `PWMLED.pulse`, `Button` with a hold, HC-SR04 `DistanceSensor` driving a lamp through
  `lamp.source = inverted(sensor)` plus `when_in_range`, `AngularServo`) and runs it on gpiozero's
  `MockFactory`, which records every pin change, so the timing is checked with no Pi. The same device code
  runs on a Pi with the default lgpio factory.
- **Show timecode (SMPTE LTC and MTC)**: `examples/timecode_sync.py` encodes and decodes LTC audio (80-bit
  biphase-mark frames, sync word, parity bit, drop-frame counting, reverse and varispeed reading) and builds
  MTC quarter frames and full-frame SysEx, then bridges LTC to MTC. To follow a console or a DAW, decode its
  LTC from an audio input and schedule cues on frame starts; to drive one, send MTC to its MIDI port. A
  receiver only has the full time after 8 quarter frames (2 frames), so it shows MTC time + 2 frames.
  `examples/timecode/ltc_ref.c` wraps libltc so the numbers are checked against the reference library.
- **Teensy Audio patches**: `examples/teensy_audio/teensy_audio_sim.py` runs a patch the way the Teensy
  Audio Library schedules it: 128-sample int16 blocks (2.9 ms at 44.1 kHz), every object's update() once
  per block in creation order, cords as `AudioConnection(src, out, dst, in)`. Build the patch there, run it
  for a few seconds, read the peak block count (AudioMemoryUsageMax) and pass that plus a margin to
  `AudioMemory()`; `to_cpp()` writes the matching declarations, patchCords and setup(). Create objects in
  signal order (inputs, synths, effects, mixers, outputs); a cord into an earlier object is the way to make a
  feedback loop and costs one block of delay.

- **Makey Makey style touch keys**: `examples/makey_style/makeymodel.py` models the board: 18 high-resistance
  pull-up inputs, each sampled every loop into a moving window, a key down when the share of low samples goes
  above bias+offset percent (settings.h defaults 55 and 5, so 60%) and up below bias-offset (50%), the stock
  keyCodes map (front: arrows, space, click; D5..D0 = w a s d f g; A5..A2 mouse moves, A1/A0 clicks) and a
  mouse ramp from 4 to 10 px every 35 loops. Use it to pick settings before reflashing (Arduino IDE plus the
  MaKey MaKey board add-on, keyCodes must keep exactly 18 values), or to test a piece that listens for the
  keys without the board. In a sketch, a Makey Makey is only a keyboard: listen for key down and key up, not
  for typed characters, and expect auto-repeat while a key is held.

## Gotchas
- Makey Makey: the inputs are high-impedance, so a weak contact (a long wet string, a light fingertip) sits
  near the threshold and picks up mains hum. In our model a moving window that spans whole mains cycles
  (40 loops at 1 kHz for 50 Hz) gives one clean press, while a 32-loop window chatters 25 times and no
  window 98 times. Raise SWITCH_THRESHOLD_OFFSET_PERC for noisy rooms, and keep the loop to the board's ground short and dry.
- Teensy Audio: an input takes one cord, so a second `AudioConnection` into the same input silently replaces
  the first; join signals with a mixer. A cord to an earlier-created object arrives one block (128 samples)
  late, so creation order is latency: the same 3-cord chain measured 0, 128 or 384 samples in the simulator.
  A NULL block (unconnected input, or allocate() failing) plays as silence, so AudioMemory one block short of
  the peak gives dropouts, not a crash. Delay lines hold pool blocks (180 ms took 64 of the demo's 67).
  Whether a writable receiver has to copy a shared block depends on whether readers created before it have
  already let go of it.
- XOD's `Continuously` is `setTimeout(ctx, 0)`, and a timeout fires only once `millis()` has moved on, so
  continuous nodes run once per millis() tick (about 976 times a second on a 16 MHz Uno, measured 1.024 ms
  apart), not on every `loop()`. The runtime's `setup()` also waits `delay(100)` before the first transaction.
- XOD's `pwm-write` sends `int(duty * 255)` (truncates; rounding would disagree on half the ramp), and
  `analogRead` comes out as `count / 1023.`; `analogWrite` of 0 or 255 turns the PWM off and sets the pin.
- `xodc transpile` from xod-cli 0.35.3 on Node 22 fails with "The error has no formatter" and no detail;
  calling `xod-fs` `loadProject` and `xod-arduino` `transformProject`/`transpile` directly (what the command
  does) works and shows real errors. npm hoists bs-platform 8 and breaks xod-project, so pin bs-platform 7.1.1.
- Never trust a bare threshold on a noisy sensor: it toggles hundreds of times when someone hovers near it
  (313 times vs 28 with hysteresis in `examples/sensor_smoothing.py`).
- A heavy EMA kills jitter but lags fast moves by seconds; the 1-euro filter keeps both low.
- Art-Net's OpCode is little-endian but its Length is big-endian. Length must be even.
- sACN universes start at 1. Use one fixed CID per sender, and remember priority decides between sources.
- An 8-bit CRC still lets roughly 1 in 256 corrupted frames through; use CRC-16 if a bad frame is costly.
- Serial bandwidth runs out fast with LEDs: 316 LEDs × 3 bytes × 30 fps needs ~285 kbaud, not 115200.
- Check the LED strip's colour order (GRB vs RGB) and the board's logic level (3.3 V vs 5 V).
- Puck.js only advertises while nothing is connected: close the Web IDE connection after uploading.
- Phidget properties like `setDataInterval` fail before attach (EPHIDGET_NOTATTACHED).
- UDP to `255.255.255.255` or multicast may be blocked by venue networks; test on the real network early.

## Where to look next
- references/protocols.md: OSC, Art-Net, sACN, MIDI, timecode (LTC, MTC), serial framing, browser hardware APIs.
- references/hardware.md: boards, sensors, addressable LEDs, power, servos and steppers.
- references/boards-ble-phidgets-gpio.md: Puck.js (Espruino BLE), Phidgets (VINT), libgpiod on BeagleBone/Pi.
- references/installation-ops.md: autostart, watchdog, kiosk, fail-safe, logging.
- examples/: `osc_loopback.py`, `dmx_packets.py`, `serial_framing.py`, `midi_file.py`, `led_mapping.py`,
  `sensor_smoothing.py`, `serial_reader.py`, `arduino_framing_check.py`, `puck_adverts.py`,
  `phidgets_to_osc.py`, `gpiod_button_led.py`, `gpiozero_mock_rig.py`, `timecode_sync.py`, `teensy_audio/teensy_audio_sim.py`, `makey_style/makeymodel.py`
  (with `timecode/ltc_ref.c`, a small libltc wrapper compiled on the fly).
- puck/: `sensor_beacon.js` (Espruino script for Puck.js).
- arduino/: `sensor_to_serial/`, `serial_to_leds/` sketches and `host_test.cpp`; `sim/` runs a sketch on a
  simulated Uno (`sim/run_avr_sim.sh out.png`: arduino-mk build, simavr harness `sim_sensor.c`, `check_avr_sim.py`).
- xod/: `threshold-dimmer/` (XOD project), `tool/` (pinned xod-cli + `transpile.js`), `sim/` (`run_xod_sim.sh`,
  simavr harness `sim_xod.c`, `check_xod_sim.py`).

## Verification status
Verified headlessly by `scripts/verify.sh` (no hardware attached):
- OSC: our encoder and python-osc 1.10 read each other's packets over a real UDP loopback socket; bytes are
  identical for the same message; bundles parse; 6 address-pattern cases pass.
- Art-Net ArtDmx and sACN: every header field checked at its offset; ArtDmx sent and received over loopback;
  sACN packet is 638 bytes with consistent PDU lengths.
- COBS matches all 7 Wikipedia reference vectors and 100 random round trips; SLIP round trips; CRC-8 check
  value 0xF4. In a noisy-stream test (5000 frames, about 100 bit flips) no corrupted frame was accepted.
- The Arduino `framing.h` compiled with g++ on the host gives byte-identical frames to pclib.py for 300
  payloads. The browser decoder in `web/webserial.html` is checked against pclib.py in Node.
- MIDI file written by pclib is read by mido 1.3 with the right notes, CC ramp, tempo (120 bpm) and length.
- LED mapping: serpentine map visits all 256 cells with neighbouring indices adjacent; the brightness limit
  keeps the frame under the budget; preview PNG checked. Sensor smoothing numbers and plot checked.
- Arduino on a simulated Uno (2026-12-16): `sensor_to_serial.ino` compiled with Ubuntu's Arduino 1.8.6 AVR core
  (2788 bytes of flash) and run for 2 s in simavr 1.6 with 1000 mV, a step to 4000 mV and a 2 Hz sine on A0:
  201 analogRead calls and 200 frames, all COBS/CRC-good with seq 0..199, frames 10.04 ms apart on average,
  every value equal (200/200) to a float32 EMA model of the sketch; the step reaches 90% after 11 frames as
  1 - 0.8^n predicts, the sine lags 4 frames (3.7 predicted). Controls: raw counts or datasheet x1024 scaling
  don't match. Plot `gallery/physical-computing/avr_sim_sensor.png`.
- XOD (2026-12-16): xod-cli 0.35.3's libraries transpile XOD's bundled `blink` example to C++ identical to
  XOD's own fixture (1689 lines). Our `threshold-dimmer` patch (analog-read A0 -> pwm-write D9; greater 0.5 ->
  digital-write D13) transpiles, compiles for an Uno (2706 bytes) and runs 2 s in simavr with a 0-5 V-0
  triangle on A0: 1857 reads, 1.024 ms apart, first at 100 ms; D9's Timer1 state (COM1A1, OCR1A, or the pin
  at 0/255) matches a float32 model of the generated code for 1856/1856 readings with 254 distinct duties;
  D13 equals VAL > 0.5 every time and switches at 2504 mV up and 2499 mV down. Control: rounding the duty
  instead of truncating disagrees 927 times. Plot `gallery/physical-computing/xod_threshold_dimmer.png`.
  Untested: the XOD IDE, uploading, other boards, XOD's own `xodc compile` (it fetches arduino-cli).
- Puck.js (2026-12-14): `sensor_beacon.js` run in Node against a small Espruino stand-in for 120 simulated
  seconds; 67 setAdvertising calls turned into advertising bytes (14 bytes, under 31), decoded back with
  every field within rounding, 6 presses forwarded once each, counter wrap handled; plot
  `gallery/physical-computing/puck_beacon_sim.png` viewed. Not run on a Puck.js or in real Espruino.
- Phidgets (phidget22 1.27, 2026-12-14): channel set up for a hub port; open times out with
  EPHIDGET_TIMEOUT and setDataInterval before attach gives EPHIDGET_NOTATTACHED, as expected with no
  device; the handler-to-OSC path checked over UDP. No Phidget attached.
- libgpiod (gpiod 2.6.0, 2026-12-14): line settings and real `EdgeEvent` objects checked, bounce rejection
  tested on scripted edges. No GPIO chip here, so not run on a BeagleBone or Pi.
- gpiozero (2.0.1, 2026-12-16) on its MockFactory, 17 checks: `pulse(1, 1)` writes the fps=25 staircase
  (50 changes, 40.2 ms median hold, 2.01 s); `bounce_time` is stored but not applied by MockPin, so a
  3-bounce press calls `when_pressed` 3 times (a 30 ms guard in the callback counts it once); `when_held`
  fires 0.30 s into a press; DistanceSensor's reading lies within the last 9 echo widths x 343.26/2, and
  the mock's threaded echo runs ~160 us long, so 0.687 m reads 0.710 m (+2.4 cm); `inverted(sensor)` drives
  the lamp to 1 - value; `when_in_range` fires once when the echo drops to 0.172 m; AngularServo duty is
  exactly (1 + (a+90)/180)/20 at 50 Hz and `detach()` turns PWM off. Correction (2026-12-17): the PNG is not
  always the same. The HC-SR04 panel draws raw echo widths from the mock's echo thread. A ping already in flight
  when the distance changes kept the old width in about 1 run in 6, which shifted the step by one bar; the plot
  is now aligned on the first near ping (new check: 0 or 1 such pings). An isolated late echo still moves one bar
  by 0.1 to 0.2 m in about 1 run in 10 (2 of 20 runs, 4 at a time, gave 0.9 instead of 0.7 or 0.3 instead of
  0.2). The other three panels are drawn on fixed time grids and do not change. Not run on a Pi, with lgpio or
  pigpio, or with real sensors.
- Timecode (2026-12-16), 24 checks, cross-checked with libltc 1.3.2 (Ubuntu `libltc-dev`): drop-frame
  frame numbers round-trip over 2 h; 1 h of 29.97 DF is 107892 frames, 3.6 ms off the wall clock, while 30 fps
  non-drop played at 29.97 drifts +3.60 s (108 frames); 00:00:59;29 steps to 00:01:00;02 and 00:09:59;29 to
  00:10:00;00, and our counter equals `ltc_frame_increment` over 18000 frames. At 25 fps and 29.97 DF our
  80-bit frames are bit-identical to libltc's encoder (30 frames each) and every frame has an even number of
  zeros, so each frame starts on a rising edge. Our decoder reads libltc's audio and libltc reads ours (90
  frames, bits identical, `off_start` within 1.5 samples). Played backwards both decoders flag reverse; at
  0.9x and 1.12x speed both read all 90 inner frames. A finite clip loses its first or last frame to the
  decoders, so the clips carry one guard frame at each end. MTC: 360 quarter frames assemble 45 times,
  mido parses the F1 bytes, backward pieces assemble too, the full-frame message for 01:00:00:00 at 25 fps
  is `F0 7F 7F 01 01 21 00 00 00 F7`, and the LTC-to-MTC bridge lands every displayed time on its frame
  start in the audio (worst 0.1% of a frame). The 3-panel PNG renders the same twice. Without gcc or
  libltc-dev the libltc checks are skipped and the rest still run.
- Teensy Audio style engine (2026-12-17), 13 checks in `teensy_audio_sim.py --selftest`: a block is 2.902 ms;
  a 440 Hz sine reads 439.7 Hz (FFT bin) at half scale; one output into 3 read-only inputs uses 1 block, and a
  writable amp updated before two peak readers copies (2 blocks) while one updated after them doesn't (1); a
  second cord into an input replaces the first (the later oscillator is heard, the replaced cord is
  reported); an empty mixer sends nothing and the output plays silence; an impulse through 3 cords arrives at
  0, 128 or 384 samples as cords run backward; a mixer<-amp loop gives taps 32767, 16384, 8192... every 128
  samples; the demo patch's AudioMemoryUsageMax is 67, and AudioMemory(67) runs with 0 failed allocations
  while 66 fails 336 times and changes 308 of 400 blocks; no blocks leak (65 held between updates = 1 on the
  backward cord + 64 in the delay); two full-scale sines clip instead of wrapping; a 100 ms delay puts the
  impulse at sample 4410; the generated sketch declares 9 objects with patchCord1..10 and passes
  `g++ -fsyntax-only` against a stand-in header; the demo renders the same twice, and three separate runs gave
  the same PNG. Render: `gallery/physical-computing/teensy_audio_patch.png`. The object maths (mixer, amp,
  envelope, delay storage) and the reference counting are this file's own model, not PJRC's code.
- Makey Makey style model (2026-12-18), 14 checks in `makey_style/makeymodel.py --selftest`: the keymap has
  18 entries with the documented defaults, 17 or 19 values are rejected, bias 0/100 and offset 0/50 are
  rejected, default thresholds are 60%/50%, untouched noisy lines give no events in 2 s, a 1 s banana touch
  gives one SPACE press and one release with the press within 40 ms, a weak 15 Mohm contact chatters 98
  times with no window and 25 times with a 32-loop window but presses once with the 40-loop window, a higher
  bias presses later and releases earlier, MOUSE_RIGHT ramps 4 to 10 px per update, a w+d chord both press,
  and the render is the same twice. Render: `gallery/physical-computing/makey_touch_keys.png`. The window
  length, pull-up value, noise and ramp formula are our reading, not the firmware's source.

Untested: the .ino sketches on real boards (uploading, real ADC noise, USB-serial timing), `serial_to_leds.ino`
(FastLED is not packaged in apt here, so it was not compiled), FastLED output, real serial
ports (pyserial), real DMX nodes and consoles, multicast on a real network, WebHID/Web Bluetooth, Web Serial
and WebMIDI in a browser, the systemd unit, Raspberry Pi GPIO on a real Pi (gpiozero only on MockFactory), the Puck.js/Phidgets/gpiod examples on real hardware, `--scan` with bleak, LTC from a real
sound card or console (analog level, cable, sample clock drift), MTC jitter on a real MIDI port, 24 and 30 fps
non-drop LTC against libltc (only 25 and 29.97 DF were cross-checked), user bits and dates, MIDI Show Control
and MMC, the generated Teensy Audio sketch compiled against the real Audio library or run on a Teensy (no
Teensy core or board here), the real library's object behaviour (envelope stages, delay memory use, mixer
rounding) and its exact sample rate, the Audio System Design Tool's export, and a real Makey Makey (its
firmware's own buffer length and filter, real skin and fruit resistance, the HID timing on a computer).
