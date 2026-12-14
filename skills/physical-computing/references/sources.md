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

Not sourced here (common practice, verify for your parts): LED current per channel, resistor/capacitor
values, level shifting, DMX refresh rates, board RAM figures, sensor ranges, servo pulse widths, driver
names in hardware.md. Check the datasheet of the exact part.
