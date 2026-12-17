"""Raspberry Pi installation logic with gpiozero, run and measured on gpiozero's own MockFactory (no Pi).

A small piece: a breathing lamp (PWMLED.pulse), a visitor button with a bounce guard and a hold gesture,
an HC-SR04 ultrasonic sensor whose distance drives a second lamp through gpiozero's source chaining
(`lamp.source = inverted(sensor)`) and fires `when_in_range`, and a pointer servo (AngularServo).
On a Pi the same device code runs unchanged with the default lgpio pin factory; here MockFactory
records every pin change with a timestamp, so the timing can be checked.

  pip install gpiozero          # 2.0.1 checked; BSD-3-Clause, pulls colorzero
  python3 examples/gpiozero_mock_rig.py --out rig.png

Things this measures (all asserted below):
- pulse(1, 1) writes 25 steps a second (fixed fps=25): 0.04, 0.08 ... 0.96, 1, 0.96 ... 0.04, 0, each held
  1/25 s. Brightness is linear in duty cycle, which looks fast-in, slow-out to the eye; feed a gamma
  curve through `source` when the fade has to look even.
- MockPin stores `bounce_time` but does not apply it, so a bouncing contact fires `when_pressed` once per
  bounce under the mock (the lgpio factory passes it to lgpio.gpio_set_debounce_micros). Keep a time guard in the callback
  if the same code has to behave under both.
- MockFactory checks that a re-used pin is PWM or not, so build the HC-SR04 (plain MockPin + MockTriggerPin)
  and the PWM devices with different `pin_class` settings.
- DistanceSensor turns the echo high time into distance (343.26 m/s / 2) and keeps the median of 9
  pings taken 60 ms apart; the mock echo is a thread with sleep(), so its pulses run long and the reading
  sits a few cm above the nominal distance. That is the software-timing error gpiozero warns about
  (PWMSoftwareFallback) and is why it recommends pigpio for this sensor on a real Pi.
- AngularServo's default 1-2 ms pulse in a 20 ms frame (50 Hz): angle a maps to duty (1 + (a+90)/180)/20.
"""
import argparse, os, statistics, sys, time, warnings
from PIL import Image, ImageDraw

C = 343.26  # gpiozero's speed of sound, m/s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='gpiozero_mock_rig.png')
    a = ap.parse_args()
    try:
        from gpiozero import Device, PWMLED, Button, AngularServo, DistanceSensor
        from gpiozero.pins.mock import MockFactory, MockPin, MockPWMPin, MockTriggerPin
        from gpiozero.tools import inverted
    except ImportError:
        print('need: pip install gpiozero'); sys.exit(1)
    warnings.simplefilter('ignore')  # PWMSoftwareFallback for DistanceSensor on a non-pigpio factory
    fails = []

    def check(ok, msg):
        print(('OK   ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)

    f = MockFactory(pin_class=MockPin); Device.pin_factory = f
    panels = {}

    # 1. HC-SR04 on plain mock pins: echo GPIO23, trigger GPIO24 (the trigger pin answers with an echo pulse)
    echo = f.pin(23)
    trig = f.pin(24, pin_class=MockTriggerPin, echo_pin=echo, echo_time=0.004)
    sensor = DistanceSensor(echo=23, trigger=24, max_distance=1, threshold_distance=0.3)
    entered = []
    sensor.when_in_range = lambda: entered.append(time.monotonic())

    # 2. visitor button on GPIO17 (pull-up, pressed = low)
    btn = Button(17, bounce_time=0.05, hold_time=0.3)
    bpin = f.pin(17)

    # 3. PWM devices: switch the factory's pin class first, or f.pin() refuses the re-used pin
    try:
        PWMLED(5); check(False, 'a PWMLED on a plain MockPin should be refused')
    except Exception as e:
        check('PWM' in type(e).__name__, f'PWMLED on a plain MockPin is refused ({type(e).__name__})')
    f.pin_class = MockPWMPin
    try:
        f.pin(24); check(False, 'the trigger pin should not be handed out again as a PWM pin')
    except ValueError as e:
        check('already in use' in str(e), 'with pin_class=MockPWMPin the factory refuses the trigger pin: ' + str(e))
    breath, lamp, servo = PWMLED(12), PWMLED(13), AngularServo(18, min_angle=-90, max_angle=90)
    bp, lp, sp = f.pin(12), f.pin(13), f.pin(18)

    # --- breathing lamp: one pulse, blocking
    bp.clear_states(); t0 = time.monotonic()
    breath.pulse(fade_in_time=1, fade_out_time=1, n=1, background=False)
    took = time.monotonic() - t0
    vals = [s.state for s in bp.states[1:]]
    ref = [i / 25 for i in range(1, 25)] + [1.0] + [1 - i / 25 for i in range(1, 25)] + [0.0]
    check(len(vals) == len(ref) and all(abs(x - y) < 1e-12 for x, y in zip(vals, ref)),
          f'pulse(1, 1) writes the fps=25 staircase: {len(vals)} changes 0.04 .. 1 .. 0.04, 0')
    holds = [s.timestamp for s in bp.states[2:]]
    check(0.035 < statistics.median(holds) < 0.05 and 1.95 < took < 2.4,
          f'each step held ~1/25 s (median {statistics.median(holds) * 1000:.1f} ms), pulse took {took:.3f} s')
    # drawn on the 1/25 s grid (step k at k/25 s); the hold times themselves are checked above
    panels['pulse'] = [(k / 25, v) for k, v in enumerate([bp.states[0].state] + vals)]

    # --- button: one bouncy press (3 contacts within 4 ms), a clean press, then a hold
    raw, guarded, held, last = [], [], [], [None]
    def on_press():
        now = time.monotonic(); raw.append(now)
        if last[0] is None or now - last[0] >= 0.03: guarded.append(now)
        last[0] = now
    btn.when_pressed = on_press
    btn.when_held = lambda: held.append(time.monotonic())
    bpin.clear_states(); tb = time.monotonic()
    for _ in range(3):
        bpin.drive_low(); time.sleep(0.001); bpin.drive_high(); time.sleep(0.001)
    bpin.drive_low(); time.sleep(0.1); bpin.drive_high()          # first press settles low for 100 ms
    time.sleep(0.2); bpin.drive_low(); time.sleep(0.1); bpin.drive_high()
    time.sleep(0.2); th = time.monotonic(); bpin.drive_low(); time.sleep(0.5); bpin.drive_high()
    check(btn.pin.bounce == 0.05 and len(raw) == 6,
          f'bounce_time=0.05 is stored but not applied by the mock: {len(raw)} when_pressed calls for 3 presses')
    check(len(guarded) == 3, f'a 30 ms time guard in the callback counts {len(guarded)} presses')
    hold_at = held[0] - th if held else -1
    check(len(held) == 1 and 0.28 < hold_at < 0.45,
          f'when_held fires once, {hold_at:.3f} s into a 0.5 s press (hold_time 0.3)')
    panels['button'] = [(round((tb0 - tb) / 0.05) * 0.05, st) for tb0, st in
                        _abs_states(bpin, tb)]
    panels['presses'] = [round((t - tb) / 0.05) * 0.05 for t in guarded]
    panels['held'] = round((held[0] - tb) / 0.05) * 0.05 if held else None

    # --- ultrasonic sensor -> lamp through source chaining
    lamp.source_delay = 0.02
    lamp.source = inverted(sensor)
    time.sleep(0.9)
    widths = _high_widths(echo)
    dist_from_widths = sorted(w * C / 2 for w in widths[-9:])
    d1 = sensor.distance
    check(len(widths) >= 9 and dist_from_widths[0] - 1e-9 <= d1 <= dist_from_widths[-1] + 1e-9,
          f'distance {d1:.4f} m lies within the last 9 echo widths x {C}/2 '
          f'({dist_from_widths[0]:.4f} .. {dist_from_widths[-1]:.4f})')
    over = statistics.median(widths) - 0.004
    check(over > 0 and d1 > 0.004 * C / 2,
          f'mock echoes run long by {over * 1e6:.0f} us (median), so it reads {d1:.3f} m for a nominal '
          f'{0.004 * C / 2:.3f} m (+{(d1 - 0.004 * C / 2) * 100:.1f} cm)')
    check(abs(lamp.value - (1 - sensor.value)) < 0.02,
          f'lamp.source = inverted(sensor): lamp {lamp.value:.3f} = 1 - {sensor.value:.3f}')
    check(not entered, 'when_in_range quiet while the visitor is beyond 0.3 m')
    n_far = len(_high_widths(echo)); trig.echo_time = 0.001; t_near = time.monotonic(); time.sleep(0.9)
    d2 = sensor.distance
    check(len(entered) == 1 and 0.15 < d2 < 0.25 and entered[0] - t_near < 0.7,
          f'visitor steps to {0.001 * C / 2:.3f} m: reads {d2:.3f} m, when_in_range fired once after '
          f'{(entered[0] - t_near) if entered else -1:.2f} s (median of 9 has to turn over)')
    check(abs(lamp.value - (1 - sensor.value)) < 0.02 and lamp.value > 0.7,
          f'lamp follows: {lamp.value:.3f}')
    lamp.source = None
    allw = _high_widths(echo)
    # A ping already in flight when echo_time changes finishes with the old width, so the first near
    # ping is n_far or n_far + 1 depending on thread timing. Align the plot on the first near ping
    # (10 far pings before it, 12 near from it, 0.1 m bins) so the PNG is the same every run.
    k = next((i for i in range(n_far, len(allw)) if allw[i] * C / 2 < 0.3), len(allw))
    check(k - n_far <= 1, f'{k - n_far} ping(s) in flight at the step kept the old width (0 or 1 expected)')
    panels['dist'] = [round(w * C / 2, 1) for w in allw[k - 10:k + 12]]
    check(len(allw) - k >= 12 and k >= 10, f'{len(allw) - k} near pings after the step (12 drawn)')

    # --- pointer servo
    duties = []
    for ang in (-90, -45, 0, 45, 90):
        servo.angle = ang
        duties.append(sp.state)
    ref_d = [(0.001 + (ang + 90) / 180 * 0.001) / 0.02 for ang in (-90, -45, 0, 45, 90)]
    check(sp.frequency == 50 and all(abs(x - y) < 1e-12 for x, y in zip(duties, ref_d)),
          f'AngularServo -90..90 -> 50 Hz, duty {duties[0]:.3f} .. {duties[-1]:.3f} (1-2 ms of 20 ms)')
    servo.detach()
    check(servo.value is None and sp.frequency is None and sp.state == 0,
          'detach() stops the pulses: value None, PWM off, pin low')
    panels['servo'] = duties

    for dev in (breath, lamp, servo, btn, sensor): dev.close()
    render(panels, a.out)
    print('wrote', a.out)
    if fails: print(f'{len(fails)} check(s) failed'); sys.exit(1)
    print('gpiozero_mock_rig: all checks passed')


def _abs_states(pin, t_ref):
    # PinState.timestamp is the time since the previous change; rebuild absolute times from t_ref.
    out, t = [], pin._last_change
    for s in reversed(pin.states):
        out.append((t, s.state)); t -= s.timestamp
    out.reverse()
    return [(max(t, t_ref), st) for t, st in out]


def _high_widths(pin):
    w, prev = [], None
    for s in pin.states:
        if prev is True and s.state is False: w.append(s.timestamp)
        prev = s.state
    return w


def render(p, path):
    W, H = 1200, 640
    img = Image.new('RGB', (W, H), (250, 250, 247)); d = ImageDraw.Draw(img)
    ink, grid = (40, 40, 40), (225, 225, 220)
    boxes = [(20, 20, 590, 300), (610, 20, 1180, 300), (20, 340, 590, 620), (610, 340, 1180, 620)]
    titles = ['breathing lamp: pulse(1, 1), duty vs time (2 s)',
              'visitor button: pin level, counted presses, hold',
              'HC-SR04: 10 pings before and 12 after the step, 0.1 m bins; red 0.3 m',
              'pointer servo: duty at -90, -45, 0, 45, 90 deg']
    for (x0, y0, x1, y1), t in zip(boxes, titles):
        d.rectangle([x0, y0, x1, y1], outline=grid); d.text((x0 + 8, y0 + 6), t, fill=ink)
    # pulse staircase
    x0, y0, x1, y1 = 40, 50, 570, 280
    sx = lambda t: x0 + (x1 - x0) * t / 2.04; sy = lambda v: y1 - (y1 - y0) * v
    pts = p['pulse']; poly = []
    for i, (t, v) in enumerate(pts):
        if i: poly.append((sx(t), sy(pts[i - 1][1])))
        poly.append((sx(t), sy(v)))
    poly.append((sx(2.04), sy(pts[-1][1])))
    for v in (0.25, 0.5, 0.75, 1): d.line([x0, sy(v), x1, sy(v)], fill=grid)
    d.line(poly, fill=(214, 96, 40), width=3)
    d.line([(sx(i / 25), sy((i / 25) ** 2.2)) for i in range(26)] + [(sx(1 + i / 25), sy((1 - i / 25) ** 2.2)) for i in range(26)],
           fill=(90, 120, 200), width=1)
    d.text((x0, y1 + 4), 'orange: duty written   blue: same fade with gamma 2.2', fill=ink)
    # button
    x0, y0, x1, y1 = 630, 60, 1160, 240
    tmax = 1.2; sx = lambda t: x0 + (x1 - x0) * min(t, tmax) / tmax
    lev = lambda s: y0 + 20 if s else y1 - 20
    st = p['button']; poly = []
    for i, (t, s) in enumerate(st):
        if i: poly.append((sx(t), lev(st[i - 1][1])))
        poly.append((sx(t), lev(s)))
    poly.append((sx(tmax), lev(st[-1][1])))
    d.line(poly, fill=(40, 40, 40), width=2)
    for t in p['presses']: d.ellipse([sx(t) - 5, y1 + 2, sx(t) + 5, y1 + 12], fill=(46, 140, 90))
    if p['held'] is not None:
        d.polygon([(sx(p['held']), y1 + 2), (sx(p['held']) - 6, y1 + 14), (sx(p['held']) + 6, y1 + 14)], fill=(200, 60, 60))
    d.text((x0, y1 + 20), 'green: counted press (3 bounces = 1)   red: when_held', fill=ink)
    # distance per ping
    x0, y0, x1, y1 = 40, 370, 570, 590
    ds = p['dist']; bw = (x1 - x0) / max(len(ds), 1)
    sy = lambda v: y1 - (y1 - y0) * v
    d.line([x0, sy(0.3), x1, sy(0.3)], fill=(200, 60, 60))
    for i, v in enumerate(ds):
        d.rectangle([x0 + i * bw + 2, sy(v), x0 + (i + 1) * bw - 2, y1], fill=(90, 120, 200) if v > 0.3 else (46, 140, 90))
    # servo
    x0, y0, x1, y1 = 640, 380, 1160, 600
    cx, cy, r = (x0 + x1) / 2, y1 - 10, 170
    import math
    d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=grid, width=2)
    for k, duty in enumerate(p['servo']):
        ang = (duty * 0.02 - 0.001) / 0.001 * 180 - 90
        a = math.radians(90 - ang)
        d.line([cx, cy, cx + r * math.cos(a), cy - r * math.sin(a)], fill=(214, 96, 40), width=3)
        d.text((cx + (r + 14) * math.cos(a) - 22 + 10 * math.cos(a), cy - (r + 14) * math.sin(a) - 12), f'{duty * 100:.2f}%', fill=ink)
    img.save(path)


if __name__ == '__main__':
    main()
