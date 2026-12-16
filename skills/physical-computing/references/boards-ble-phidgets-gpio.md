# Puck.js, Phidgets and Linux SBC GPIO (BeagleBone and friends)

Three ways to get sensors into a piece without writing microcontroller firmware in C++.

## Puck.js (Espruino, BLE)
A coin-cell Bluetooth LE button with light, temperature and magnetometer sensors (v2 adds an
accelerometer/gyro), programmed in JavaScript through the Espruino Web IDE.
- Sensors: `Puck.light()` (uncalibrated 0..1), `E.getTemperature()` (degrees C), `E.getBattery()` (% for a
  CR2032), `Puck.mag()` ({x,y,z}), v2: `Puck.accel()`. Button: `setWatch(fn, BTN, {edge:"rising",
  debounce:50, repeat:true})`. LEDs: `LED1` red, `LED2` green, `LED3` blue.
- **Beacon pattern** (`puck/sensor_beacon.js`): no connection at all. Put values in advertising data with
  `NRF.setAdvertising({}, {manufacturer:0x0590, manufacturerData:[bytes...]})`. 0x0590 is Espruino's
  company ID and may be used freely. Any number of computers can listen, there is no pairing, and the
  battery lasts far longer than with a held connection. Puck.js stops advertising while connected, so
  disconnect the IDE after uploading. Manufacturer data needs firmware 1v95+.
- Size: Espruino warns that data much over ~21 bytes may throw `DATA_SIZE`; the whole legacy advertising
  packet is 31 bytes (flags 3 + manufacturer header 4 leaves room for about 24). Keep payloads small and
  versioned (byte 0 = format).
- Readers: Python `bleak` (`BleakScanner(callback)`, `advertisement_data.manufacturer_data[0x0590]`),
  Node `noble` (`manufacturerData` starts `0x90 0x05`, the ID little-endian). `examples/puck_adverts.py`
  decodes, drops repeats by a sequence byte, counts presses across the counter wrap and sends OSC.
- The other way is a connection over the Nordic UART service (the Web Bluetooth console the IDE uses):
  lower latency, two-way, but one central at a time and more battery.
- Pick the advertising `interval` for the job: a button wants ~100-200 ms, a slow sensor seconds.

## Phidgets (USB / VINT)
Ready-made sensor and actuator modules on a USB hub (VINT). Every function is a *channel* class
(`VoltageRatioInput`, `DigitalInput`, `TemperatureSensor`, ...).
- Simple analog sensors plug into a VINT hub port and are read as `VoltageRatioInput` with
  `setIsHubPortDevice(True)` and `setHubPort(n)`. The value is sensor voltage / supply voltage (0..1),
  which is why it doesn't drift when USB 5 V sags (4.4-5.25 V); convert to units with the sensor's own
  formula or `setSensorType`.
- Flow: create channel → set addressing (hub port, `setDeviceSerialNumber` when several hubs) → set
  handlers → `openWaitForAttachment(ms)` → properties like `setDataInterval` and
  `setVoltageRatioChangeTrigger` *after* attach (before attach they raise EPHIDGET_NOTATTACHED; set them
  in the attach handler so they survive a replug) → `close()`.
- Handlers run on the library's thread: hand data to your render loop through a queue or UDP/OSC.
- The PyPI `Phidget22` wheel worked here without a separate driver install; on other platforms install
  libphidget22 from phidgets.com. A Phidget Network Server lets another machine open the same channels.

## Linux single-board computers: libgpiod (BeagleBone, Raspberry Pi)
Use the GPIO character device through libgpiod (the approach the BeagleBone Cookbook's gpiod examples take).
- Header names (BeagleBone `P9_12`) are not line numbers. Run `gpioinfo` to list chips and lines and
  find the chip and offset for your pin.
- libgpiod v2 Python (`pip install gpiod`, bundles the C library): `gpiod.request_lines(path, consumer=...,
  config={line: gpiod.LineSettings(...)})` returns a request with `get_value`, `set_value`,
  `wait_edge_events(timeout)` and `read_edge_events()`. Edge events are timestamped by the kernel
  (`timestamp_ns`), so a slow Python loop never misses a press.
- `LineSettings(direction=Direction.INPUT, bias=Bias.PULL_UP, active_low=True, edge_detection=Edge.BOTH,
  debounce_period=timedelta(milliseconds=10))` for a button to GND; `Direction.OUTPUT` with
  `output_value` for an LED. Not every GPIO controller supports bias or hardware debounce, so keep a
  software guard too (`examples/gpiod_button_led.py`).
- On a Pi, gpiozero (`pip install gpiozero`, preinstalled on Raspberry Pi OS) wraps the same lines in
  device classes and picks lgpio by default; see the next section.
- The BeagleBone Cookbook's gpiod examples report about 300 kHz (C) and 57 kHz (Python) for toggling
  one pin: fine for buttons and relays, too slow for LED strip data or audio. Use the PRUs, a SPI
  peripheral or a microcontroller for those.

## Raspberry Pi: gpiozero device classes, tested without a Pi
gpiozero 2.0 (BSD-3-Clause) gives a Pi installation one object per part: `LED`, `PWMLED`, `Button`,
`DistanceSensor` (HC-SR04), `AngularServo`, `MotionSensor`, `LightSensor` and more, plus `source`/`values`
chaining. `examples/gpiozero_mock_rig.py` runs a small piece on `MockFactory`, gpiozero's fake pin
factory, and checks it from the recorded pin changes.
- Mock setup: `Device.pin_factory = MockFactory()`. Each mock pin keeps `states`, a list of
  `PinState(timestamp, state)` where timestamp is the time since the previous change; drive inputs with
  `pin.drive_low()` / `drive_high()`. PWM devices need `MockPWMPin`, and the factory refuses to hand a pin out
  again as the other kind, so set `factory.pin_class` before building each group (HC-SR04 on plain pins with
  `MockTriggerPin(echo_pin=..., echo_time=...)` for the trigger, then `pin_class = MockPWMPin` for LEDs and
  servos).
- `PWMLED.pulse(fade_in, fade_out)` steps at a fixed 25 per second and is linear in duty. For a fade that
  looks even, drive the LED from a gamma-corrected generator through `source` instead.
- `Button(bounce_time=...)`: MockPin keeps the value but does not filter (the lgpio factory passes it to lgpio's
  debounce). Code that must behave the same under the mock and on a Pi should also ignore presses within a
  few tens of ms of the last edge. `hold_time` + `when_held` gives a long-press gesture.
- `DistanceSensor`: distance = echo high time x 343.26 / 2, median of `queue_len=9` pings taken every 60 ms,
  so a step change shows after about half a second; `threshold_distance` drives `when_in_range` /
  `when_out_of_range`. Timing by threads and sleep reads a few cm long (gpiozero warns with
  `PWMSoftwareFallback` and suggests the pigpio factory for this sensor).
- Source chaining: `lamp.source = inverted(sensor)` copies 1 - value every `source_delay` (0.01 s by
  default; the example uses 0.02). `gpiozero.tools` has more (`scaled`, `negated`, `averaged`, `any_values`).
- `AngularServo(min_angle=-90, max_angle=90)`: 50 Hz, 1-2 ms pulses by default; many hobby servos need
  `min_pulse_width=0.5/1000, max_pulse_width=2.5/1000` for their full travel. `detach()` stops the pulses so
  the servo stops holding (and buzzing).
- Not run here: a real Pi, the lgpio and pigpio factories, real sensor noise and servo load.
