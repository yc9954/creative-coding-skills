# Hardware for installations

## Boards (from awesome-creative-coding's Hardware list and common practice)
| Board | Use it for | Notes |
|---|---|---|
| Arduino Uno / Nano | sensors, servos, a few hundred LEDs | 5 V logic, 2 KB RAM: one RGB byte per LED limits strips to a few hundred |
| Teensy 4.x | many LEDs, fast USB serial, USB-MIDI device | 3.3 V logic; OctoWS2811 drives 8 strips in parallel |
| ESP32 | Wi-Fi/Bluetooth sensors, Art-Net/sACN LED nodes | 3.3 V logic; WLED firmware is a ready-made LED node |
| Raspberry Pi | the "computer" of a small installation | Linux, HDMI out, GPIO; run the app as a systemd service |
| Puck.js / micro:bit | battery BLE buttons and sensors | Web Bluetooth from a browser, or advertising beacons (boards-ble-phidgets-gpio.md) |
| Phidgets (VINT hub) | plug-in sensors and relays, no soldering or firmware | Python/JS/C# library, see boards-ble-phidgets-gpio.md |
| BeagleBone | Linux board with many GPIO and real-time PRUs | libgpiod for GPIO, see boards-ble-phidgets-gpio.md |
| Makey Makey | touch anything conductive → keyboard keys and mouse | acts as a USB keyboard/mouse; 18 inputs, reflash keys and thresholds with the MaKey MaKey Arduino add-on; model in `examples/makey_style/makeymodel.py` |
| Leap Motion / Ultraleap | hand tracking (skeletal hands in mm) | see the computer-vision-input skill: `references/depth-and-hardware.md` and `examples/leap_style/leapmodel.py` |
| AxiDraw | pen plotting | see the plotter-svg skill |

## Sensors
- Analog (pot, LDR, FSR, IR distance): `analogRead`, then smooth (EMA or 1-euro, see
  `examples/sensor_smoothing.py`) and add hysteresis before using it as a trigger.
- Ultrasonic (HC-SR04): ~2 cm to a few metres, noisy and slow-ish; median-of-5 then EMA.
- PIR: on/off presence with a hold time; good for waking an installation, not for position.
- Capacitive touch: ESP32 and Teensy have touch pins; Arduino uses the CapacitiveSensor library.
- For people tracking at a table or floor, a depth camera or overhead camera is usually better than
  many discrete sensors (computer-vision-input skill).

## Addressable LEDs (WS2812B, SK6812, APA102)
- FastLED: `CRGB leds[N]; FastLED.addLeds<WS2812B, PIN, GRB>(leds, N); ... FastLED.show();`. Check your
  strip's colour order (GRB is common for WS2812B).
- Power: take the current per channel from the datasheet (or measure one LED at full white), then use
  `pclib.power_budget` / `limit_brightness`. Inject power every metre or so on long runs, use a supply
  with headroom (the example keeps 20 %), and put a fuse per run.
- Data: a 300-500 ohm resistor at the strip's data input and a capacitor across the supply are common
  practice; 3.3 V boards may need a level shifter for 5 V strips.
- Gamma: LEDs are linear in PWM, eyes are not; apply a gamma table (`pclib.gamma_table(2.2)`) on the
  computer side and keep `setBrightness` at 255 so you don't lose bits twice.
- Pixel mapping: keep a table of LED index → (x, y) in canvas space (serpentine matrices, rings,
  custom shapes) and sample the sketch's canvas at those points. `examples/led_mapping.py` does this.

## Steppers and servos
- Hobby servos: 50 Hz pulses 1-2 ms; power them from a separate 5-6 V supply with a common ground.
- Steppers: a driver (A4988, TMC2209) plus AccelStepper for acceleration ramps; home against a limit switch.
