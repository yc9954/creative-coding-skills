"""Makey Makey style touch-to-keyboard model, in plain Python (no board needed).

What the sources say (SparkFun MaKey MaKey Advanced Guide and the sparkfun/MaKeyMaKey README):
  - every input is a high-resistance pull-up; touching it through skin, fruit or play-dough pulls it toward
    ground, and because the resistance is so high the line picks up noise, so "a moving window averager is
    used to lowpass the noise"; the ATmega32u4 then talks to the computer as a USB HID keyboard and mouse.
  - the firmware's keyCodes array has exactly 18 entries: front pads up, down, left, right, space, click;
    back-left header D5..D0 = w a s d f g; back-right header A5..A2 = mouse up, down, left, right,
    A1 = left click, A0 = right click.
  - settings.h: SWITCH_THRESHOLD_OFFSET_PERC 5 (1..49), SWITCH_THRESHOLD_CENTER_BIAS 55 (1..99, never 0 or 100;
    higher = easier to release, lower = easier to press), MOUSE_MOTION_UPDATE_INTERVAL 35 loops,
    PIXELS_PER_MOUSE_STEP 4, MOUSE_RAMP_SCALE 150 (0 = no ramp), MOUSE_MAX_PIXELS 10.

Our reading (not stated in those pages, so treat as a model, not the firmware):
  - each loop samples every pin as one bit (1 when the voltage is below half supply) into a moving window,
    and the key goes down when the share of 1-bits rises above bias+offset percent and up when it falls
    below bias-offset percent. That matches what the comments say the two settings do.
  - the window length, the loop rate, the pull-up value and the noise level are parameters we chose. In this
    model the window works best when it spans whole mains cycles (40 loops = two 50 Hz cycles at 1 kHz);
    a 32-loop window leaves part of the hum in and a weak touch chatters (see the selftest).
  - mouse speed ramps linearly from PIXELS_PER_MOUSE_STEP with the time held, capped at MOUSE_MAX_PIXELS.

  python3 makeymodel.py --selftest [--out makey_touch_keys.png]
"""
import argparse, math, random, sys

KEYMAP = ['UP', 'DOWN', 'LEFT', 'RIGHT', 'SPACE', 'CLICK',                    # front pads
          'w', 'a', 's', 'd', 'f', 'g',                                         # D5..D0
          'MOUSE_UP', 'MOUSE_DOWN', 'MOUSE_LEFT', 'MOUSE_RIGHT', 'MOUSE_LEFT_CLICK', 'MOUSE_RIGHT_CLICK']  # A5..A0
PIN_NAMES = ['up', 'down', 'left', 'right', 'space', 'click', 'D5', 'D4', 'D3', 'D2', 'D1', 'D0',
             'A5', 'A4', 'A3', 'A2', 'A1', 'A0']


class Settings:
    def __init__(self, offset=5, bias=55, motion_interval=35, px_step=4, ramp=150, max_px=10, window=40):
        if not 1 <= offset <= 49: raise ValueError('SWITCH_THRESHOLD_OFFSET_PERC must be 1..49')
        if not 1 <= bias <= 99: raise ValueError('SWITCH_THRESHOLD_CENTER_BIAS must be 1..99')
        self.offset, self.bias, self.window = offset, bias, window
        self.motion_interval, self.px_step, self.ramp, self.max_px = motion_interval, px_step, ramp, max_px

    @property
    def press_pct(self): return self.bias + self.offset

    @property
    def release_pct(self): return self.bias - self.offset


def check_keymap(codes):
    if len(codes) != 18: raise ValueError('keyCodes must hold exactly 18 values, got %d' % len(codes))
    return list(codes)


def pin_voltage(t, contact_ohm, rng, pullup_ohm=22e6, vcc=5.0, hum=1.6, hiss=0.35):
    """Divider between the pull-up and whatever closes the loop to ground (None = untouched), plus
    mains hum and hiss that a high-impedance line picks up. Values are model parameters."""
    v = vcc if contact_ohm is None else vcc * contact_ohm / (pullup_ohm + contact_ohm)
    v += hum * math.sin(2 * math.pi * 50 * t) + rng.gauss(0, hiss)
    return min(vcc, max(0.0, v))


class Input:
    def __init__(self, s):
        self.s, self.bits, self.pressed = s, [0] * s.window, False

    def update(self, bit):
        self.bits.pop(0); self.bits.append(bit)
        pct = 100.0 * sum(self.bits) / len(self.bits)
        if not self.pressed and pct > self.s.press_pct: self.pressed = True; return pct, 'press'
        if self.pressed and pct < self.s.release_pct: self.pressed = False; return pct, 'release'
        return pct, None


class MakeyModel:
    """Runs all 18 inputs. contact(i, t) returns the ohms to ground on pin i at time t, or None."""
    def __init__(self, settings=None, keymap=KEYMAP, loop_hz=1000, seed=1):
        self.s = settings or Settings()
        self.keymap = check_keymap(keymap)
        self.inputs = [Input(self.s) for _ in range(18)]
        self.dt, self.rng = 1.0 / loop_hz, random.Random(seed)
        self.events, self.mouse, self.held = [], [0, 0], [0] * 18
        self.loop = 0

    def step(self, contact):
        t = self.loop * self.dt
        trace = []
        for i, inp in enumerate(self.inputs):
            v = pin_voltage(t, contact(i, t), self.rng)
            pct, ev = inp.update(1 if v < 2.5 else 0)
            trace.append((v, pct))
            if ev: self.events.append((round(t, 4), self.keymap[i], ev)); self.held[i] = 0
            if inp.pressed: self.held[i] += 1
        self.loop += 1
        if self.loop % self.s.motion_interval == 0: self._move()
        return trace

    def mouse_pixels(self, held_loops):
        if self.s.ramp == 0: return self.s.px_step
        return min(self.s.max_px, int(self.s.px_step * (1 + held_loops / self.s.ramp)))

    def _move(self):
        d = {'MOUSE_UP': (0, -1), 'MOUSE_DOWN': (0, 1), 'MOUSE_LEFT': (-1, 0), 'MOUSE_RIGHT': (1, 0)}
        for i, k in enumerate(self.keymap):
            if k in d and self.inputs[i].pressed:
                px = self.mouse_pixels(self.held[i])
                self.mouse[0] += d[k][0] * px; self.mouse[1] += d[k][1] * px

    def run(self, contact, seconds):
        return [self.step(contact) for _ in range(int(seconds / self.dt))]


def touches(spans):
    """spans: {pin: [(t0, t1, ohms), ...]} -> contact function."""
    def f(i, t):
        for t0, t1, ohm in spans.get(i, []):
            if t0 <= t < t1: return ohm
        return None
    return f


def count(events, key, kind): return sum(1 for _, k, e in events if k == key and e == kind)


def selftest():
    res = []
    def ck(name, ok): res.append(ok); print(('PASS ' if ok else 'FAIL ') + name)

    ck('keyCodes has 18 entries and front/back defaults', len(KEYMAP) == 18 and KEYMAP[6] == 'w'
       and KEYMAP[11] == 'g' and KEYMAP[15] == 'MOUSE_RIGHT' and KEYMAP[17] == 'MOUSE_RIGHT_CLICK')
    bad = 0
    for n in (17, 19):
        try: check_keymap(['x'] * n)
        except ValueError: bad += 1
    ck('keyCodes of 17 or 19 values is rejected', bad == 2)
    bad = 0
    for kw in ({'bias': 0}, {'bias': 100}, {'offset': 0}, {'offset': 50}):
        try: Settings(**kw)
        except ValueError: bad += 1
    ck('settings.h ranges: bias 0/100 and offset 0/50 rejected', bad == 4)
    s = Settings()
    ck('default thresholds press above 60%, release below 50%', (s.press_pct, s.release_pct) == (60, 50))

    m = MakeyModel(seed=3); m.run(touches({}), 2.0)
    ck('untouched noisy lines give no key events in 2 s', m.events == [])

    banana = touches({4: [(0.5, 1.5, 2e6)]})            # space pad held through a banana for 1 s
    m = MakeyModel(seed=4); m.run(banana, 2.0)
    ck('one 1 s touch gives exactly one SPACE press and one release', m.events and
       count(m.events, 'SPACE', 'press') == 1 and count(m.events, 'SPACE', 'release') == 1 and len(m.events) == 2)
    press_t = [t for t, k, e in m.events if e == 'press'][0]
    ck('press lands within 40 ms of contact', 0.5 <= press_t < 0.54)

    marginal = touches({0: [(0.2, 1.8, 15e6)]})          # weak contact, mean voltage near half supply
    raw = MakeyModel(Settings(window=1, offset=49, bias=50), seed=5); raw.run(marginal, 2.0)
    avg = MakeyModel(seed=5); avg.run(marginal, 2.0)
    n_raw, n_avg = count(raw.events, 'UP', 'press'), count(avg.events, 'UP', 'press')
    ck('weak contact: window of 1 chatters (%d presses), 40-loop window gives %d' % (n_raw, n_avg),
       n_raw > 20 and n_avg == 1)
    odd = MakeyModel(Settings(window=32), seed=5); odd.run(marginal, 2.0)
    n_odd = count(odd.events, 'UP', 'press')
    ck('a 32-loop window (not whole 50 Hz cycles) still chatters on it (%d presses)' % n_odd, n_odd > 5)

    def lat(bias):
        mm = MakeyModel(Settings(bias=bias), seed=6); mm.run(touches({5: [(0.2, 0.8, 2e6)]}), 1.2)
        ts = {e: t for t, k, e in mm.events if k == 'CLICK'}
        return ts['press'] - 0.2, ts['release'] - 0.8
    lo, hi = lat(40), lat(70)
    ck('higher bias: later press, earlier release', hi[0] > lo[0] and hi[1] < lo[1])

    m = MakeyModel(seed=7); m.run(touches({15: [(0.0, 3.0, 1e6)]}), 3.0)
    steps = []; mm = MakeyModel(seed=7); prev = 0
    for _ in range(3000):
        mm.step(touches({15: [(0.0, 3.0, 1e6)]}))
        if mm.mouse[0] != prev: steps.append(mm.mouse[0] - prev); prev = mm.mouse[0]
    ck('MOUSE_RIGHT ramps 4 -> 10 px per update every 35 loops', steps[0] == 4 and max(steps) == 10
       and steps == sorted(steps) and m.mouse[1] == 0 and m.mouse[0] > 0)

    chord = touches({6: [(0.3, 1.0, 1e6)], 9: [(0.3, 1.0, 1e6)]})
    m = MakeyModel(seed=8); m.run(chord, 1.5)
    ck('w and d held together both press and release', all(count(m.events, k, e) == 1
       for k in 'wd' for e in ('press', 'release')))
    return res


DEMO = {4: [(0.15, 0.55, 2e6), (0.75, 0.95, 2e6)], 0: [(0.25, 1.15, 15e6)], 6: [(0.5, 1.05, 1e6)]}


def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 340
    im = Image.new('RGB', (W, H), (14, 16, 22)); d = ImageDraw.Draw(im)
    raw = MakeyModel(Settings(window=1, offset=49, bias=50), seed=11)
    m = MakeyModel(seed=11)
    f = touches(DEMO); secs = 1.3
    tr = m.run(f, secs); raw.run(f, secs)
    n = len(tr); x = lambda k: 40 + int(k / n * (W - 60))
    # panel 1: space pad voltage (pin 4)
    d.text((40, 6), 'SPACE pad voltage (22 Mohm pull-up, banana = 2 Mohm, hum + hiss)', fill=(200, 200, 210))
    y1 = lambda v: 110 - int(v / 5 * 90)
    d.line([(40, y1(2.5)), (W - 20, y1(2.5))], fill=(80, 80, 90))
    d.line([(x(k), y1(tr[k][4][0])) for k in range(n)], fill=(90, 170, 255))
    # panel 2: moving-window share for pin 4 with thresholds
    d.text((40, 120), '40-loop moving-window share of low samples, press > 60%, release < 50%', fill=(200, 200, 210))
    y2 = lambda p: 220 - int(p / 100 * 85)
    for p, c in ((60, (240, 120, 90)), (50, (120, 220, 140))): d.line([(40, y2(p)), (W - 20, y2(p))], fill=c)
    d.line([(x(k), y2(tr[k][4][1])) for k in range(n)], fill=(250, 210, 90))
    # panel 3: key events, averaged vs window of 1
    d.text((40, 230), 'key events: moving window (top) vs window of 1 (bottom)', fill=(200, 200, 210))
    rows = [('SPACE', 250), ('UP', 270), ('w', 290)]
    for name, y in rows:
        d.text((8, y - 4), name, fill=(170, 170, 180))
        for evs, dy, col in ((m.events, 0, (120, 220, 140)), (raw.events, 10, (240, 120, 90))):
            down = None
            for t, k, e in evs:
                if k != name: continue
                if e == 'press': down = t
                elif down is not None:
                    d.rectangle([x(down / m.dt), y + dy, max(x(down / m.dt) + 1, x(t / m.dt)), y + dy + 6], fill=col); down = None
    d.text((40, 322), 'raw presses %d, averaged presses %d' % (sum(1 for e in raw.events if e[2] == 'press'),
                                                             sum(1 for e in m.events if e[2] == 'press')), fill=(150, 150, 160))
    im.save(out)
    return im


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--selftest', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args()
    if a.selftest:
        r = selftest()
        if a.out:
            from PIL import ImageStat
            im1 = render(a.out); im2 = render(a.out + '.2.png')
            import os; same = im1.tobytes() == im2.tobytes(); os.remove(a.out + '.2.png')
            sd = max(ImageStat.Stat(im1).stddev)
            print(('PASS ' if same else 'FAIL ') + 'render is deterministic'); r.append(same)
            print(('PASS ' if sd > 10 else 'FAIL ') + 'render is not blank (stddev %.1f)' % sd); r.append(sd > 10)
        print('%d/%d checks passed' % (sum(r), len(r)))
        sys.exit(0 if all(r) else 1)
    elif a.out: render(a.out)
