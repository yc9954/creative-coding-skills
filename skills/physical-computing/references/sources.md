# Sources (pages actually opened)

- https://opensoundcontrol.stanford.edu/spec-1_0.html — OSC 1.0: padding, type tags, bundles, timetags, pattern matching, TCP size prefix.
- https://art-net.org.uk/downloads/art-net.pdf — Art-Net 4: ArtDmx byte layout, OpCode 0x5000 low byte first, port 6454, 15-bit Port-Address, length even 2-512.
- https://api-docs.esphome.io/e131__packet_8cpp_source — E1.31 packet struct (field order and sizes; offsets derived), ACN identifier, vectors 4/2/2, multicast 239.255.hi.lo.
- https://unpkg.com/sacn@4.6.2/readme.md — sACN uses UDP port 5568 on 239.255.x.x.
- https://www.midi.org/specifications-old/item/table-1-summary-of-midi-message — MIDI status bytes, data ranges, clock 24 ppqn.
- https://en.wikipedia.org/wiki/Consistent_Overhead_Byte_Stuffing — COBS algorithm, overhead bound and the reference vectors used in the tests.
- https://www.rfc-editor.org/rfc/rfc1055.txt — SLIP END/ESC/ESC_END/ESC_ESC values and rules.
- https://gery.casiez.net/1euro/ — 1-euro filter parameters (mincutoff, beta) and tuning order. The alpha formula in pclib follows the CHI 2012 paper, which was not re-opened here.
- https://fastled.io/docs/ — FastLED addLeds / CRGB / show basics and colour-order template argument.
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API — secure context, requestPort on user activation, reader loop pattern, limited availability.
- https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API — requestMIDIAccess, onmidimessage data, permissions.
- https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html — Restart=always, RestartSec, Type=notify, WatchdogSec.
- awesome-creative-coding readme (local clone of github.com/terkelg/awesome-creative-coding) — the Hardware list this skill covers.

## Puck.js, Phidgets, libgpiod (2026-12-14)
- https://espruino.com/BLE+Advertising — NRF.setAdvertising with manufacturer 0x0590 and manufacturerData, the DATA_SIZE warning, firmware 1v95, reading with noble, bleak and bluepy.
- https://www.espruino.com/Puck.js — Puck.light(), E.getTemperature(), E.getBattery(), Puck.mag(), Puck.accel(), BTN with setWatch, LED1-3, advertising interval option.
- https://espruino.com/ReferencePUCKJS — setWatch options (edge, debounce, repeat), BTN and LED variables, setInterval.
- https://phidgets.com/docs/Voltage_Ratio_Input_Guide — what a voltage ratio is and why it is used (USB 5 V varies 4.4-5.25 V).
- https://context7.com/websites/phidgets/llms.txt — Phidgets documentation extract: Python VoltageRatioInput with setIsHubPortDevice, setHubPort, setOnVoltageRatioChangeHandler, openWaitForAttachment, close; network server tools.
- https://pypi.org/project/gpiod/ — libgpiod v2 Python bindings 2.6.0: request_lines, LineSettings, Direction/Value, vendored libgpiod, LGPL-2.1-or-later.
- https://gitbook.beagleboard.org/books/beaglebone-cookbook/02sensors/code/gpiod — BeagleBone gpiod examples, gpioinfo tip, measured toggle speeds.
- Installed packages read locally: phidget22 1.27.20261112 (method names, error codes) and gpiod 2.6.0 (EdgeEvent fields, LineSettings signature, Edge/Bias enums).

## Arduino on a simulated Uno (2026-12-16)
- https://onlinedocs.microchip.com/oxy/GUID-173AD72D-41FE-4760-A93C-7078A02BD908-en-US-7.1.1/GUID-A7D4065A-55C0-4D2E-9736-13E9FDEA4B95.html — AVR single-ended ADC result = Vin * 1024 / Vref (ATtiny102/104 datasheet; same formula as the ATmega328P's).
- Read locally from Ubuntu packages: /usr/include/simavr (sim_avr.h vcc/avcc/aref in mV, avr_adc.h "send ADC_IRQ_ADC* with millivolts" on ADC_IRQ_OUT_TRIGGER, avr_uart.h UART_IRQ_OUTPUT and AVR_UART_FLAG_STDIO), /usr/share/arduino/Arduino.mk and arduino-mk-vars.md (BOARD_TAG, ARDUINO_DIR, OBJDIR), the Arduino 1.8.6 AVR core (millis via timer0 overflow, analogRead on AVCC by default).
- The 1023-vs-1024 scaling in simavr is measured (200/200 frames match only with 1023), not read in its source.

Not sourced here (common practice, verify for your parts): LED current per channel, resistor/capacitor
values, level shifting, DMX refresh rates, board RAM figures, sensor ranges, servo pulse widths, driver
names in hardware.md. Check the datasheet of the exact part.

## XOD transpiled and run on a simulated Uno (2026-12-16)
- https://www.skypack.dev/view/xod-cli — xod-cli README: `xodc transpile [entrypoint] -o file -w workspace`, entrypoint forms, `xodc compile -b arduino:avr:uno`.
- npm registry metadata for xod-cli (`npm view xod-cli`): version 0.35.3, AGPL-3.0, last published 2022, `xodc` bin, dependencies.
- Read locally in the installed packages: xod-cli `lib/commands/transpile.js` and `lib/listrTasks.js` (loadProject -> transformProject -> transpile), the bundled workspace `__lib__/xod/gpio/{analog-read,pwm-write,digital-write}` and `core/{greater,continuously}` patch.xodp/patch.cpp, `blink/main/patch.xodp` (patch format) and `blink/__fixtures__/arduino.cpp`, the generated runtime (`setup()` delay(100), `isTimedOut`).
- ATmega328P register addresses used in sim_xod.c (PORTB 0x25, TCCR1A 0x80, OCR1A 0x88/0x89) are from the datasheet's register summary as remembered, not a page opened this run; the logged values matching the model 1856/1856 confirm them.

## gpiozero on MockFactory (2026-12-16)
- https://gpiozero.readthedocs.io/en/stable/api_pins.html — pin factories: lgpio default on a Pi, MockFactory never loaded by default, `pin_class`, MockPWMPin, MockTriggerPin, bounce defined as edge-detection bounce elimination.
- https://gpiozero.readthedocs.io/en/rtd/_sources/source_values.rst.txt — source/values chaining, `source_delay` default 0.01 s, source tools.
- Installed package gpiozero 2.0.1.post3 (BSD-3-Clause) read locally: `pins/mock.py` (MockPin states, `_set_bounce` stores only, MockTriggerPin echo thread, factory PWM/non-PWM check), `output_devices.py` (`_blink_device` fps=25, AngularServo pulse widths), `input_devices.py` (DistanceSensor `_read`, speed of sound 343.26, queue_len 9, sample_wait 0.06), `mixins.py` (source copying).

## Show timecode, SMPTE LTC and MTC (2026-12-16)
- https://en.wikipedia.org/wiki/Linear_timecode — LTC bit layout table, biphase mark coding, sync word and reverse detection, drop-frame rule, the polarity bit that keeps the count of zeros even.
- https://en.wikipedia.org/wiki/MIDI_timecode — quarter-frame message layout, rate codes, full-frame SysEx, reverse piece order, the 2-frame delay before a receiver has the full time.
- https://manpages.ubuntu.com/manpages/noble/man3/ltc.h.3.html — libltc API: `ltc_decoder_*`, `ltc_encoder_*`, `ltc_frame_increment`, LTCFrameExt `off_start`/`off_end`/`reverse`, 40 us rise time, -3 dBFS default level.
- Read locally: `/usr/include/ltc.h` from Ubuntu's libltc-dev 1.3.2 (LTCFrame bitfields, SMPTETimecode, `LTC_TV_*` standards, `LTC_USE_DATE` and other flags).

## Teensy Audio Library (2026-12-17)
- https://www.pjrc.com/teensy/td_libs_AudioConnection.html — AudioConnection(source, port, destination, port) and the
  short form, connect()/disconnect(), fan-out to any number of inputs, one cord per input ("only the last
  connection will work"), AudioMemory(n), 128-sample blocks (about 2.9 ms), AudioMemoryUsage/UsageMax/MaxReset,
  creation order and the 1-block delay of backward cords.
- https://pjrc.com/teensy/td_libs_AudioNewObjects.html — AudioStream, update() every 128 samples from a low-priority
  interrupt, AUDIO_BLOCK_SAMPLES, int16 data, receiveReadOnly / receiveWritable (copy when shared), transmit,
  allocate (old contents, may return NULL), release every block, NULL input as silence.
- https://pjrc.com/teensy/td_libs_Audio.html — 16-bit 44.1 kHz audio, the Audio System Design Tool exports
  Arduino code. No library code was read or copied; the simulator is our own.
- https://learn.sparkfun.com/tutorials/makey-makey-advanced-guide/programming-the-makey-makey — the 18-value
  keyCodes array and its default map (front arrows, space, click; D5..D0 = w a s d f g; A5..A2 mouse moves,
  A1/A0 clicks), settings.h (SWITCH_THRESHOLD_OFFSET_PERC 5, SWITCH_THRESHOLD_CENTER_BIAS 55 with what raising
  or lowering it does, MOUSE_MOTION_UPDATE_INTERVAL 35, PIXELS_PER_MOUSE_STEP 4, MOUSE_RAMP_SCALE 150,
  MOUSE_MAX_PIXELS 10) and reflashing with the MaKey MaKey Arduino add-on. The full-guide page did not load.
- https://github.com/sparkfun/MaKeyMaKey — README: high-resistance switching picks up noise, so a moving
  window averager lowpasses it; ATmega32u4 as USB HID; code described as beerware, hardware CC BY-SA 4.0;
  archived. No firmware code was read or copied; `examples/makey_style/makeymodel.py` is our own.
- https://en.wikipedia.org/wiki/Makey_Makey — origin (Jay Silver and Eric Rosenbaum, MIT Media Lab Lifelong
  Kindergarten), 32U4 with a pull-up resistor array sensing low voltages, keyboard/mouse over USB HID.
