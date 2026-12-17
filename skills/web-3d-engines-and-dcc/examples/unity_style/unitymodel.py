#!/usr/bin/env python3
"""Unity behaviour that creative-coding ports trip over, modelled in Python so it can be checked without the
Unity editor. Written from the Unity manual and scripting reference (pages listed in references/sources.md);
our own code, nothing taken from Unity's C# reference source (reference-only licence, not read).

What it makes runnable:
- Euler angles: Transform.eulerAngles / Quaternion.Euler rotate about Z, then X, then Y ("in that order",
  scripting reference). Angles are modulo 360 and one rotation has several Euler triples, so values read back
  can differ from the ones assigned.
- Time: each frame deltaTime = min(real elapsed, Time.maximumDeltaTime) (default 1/3 s, manual); Time.time
  advances by that capped amount; fixed updates run while Time.time is at least one fixedDeltaTime ahead of
  the fixed clock (the manual's time-logic flowchart), so a frame has 0, 1 or several FixedUpdate calls and a
  hitch is bounded by maximumDeltaTime / fixedDeltaTime.
- Event order: Awake then OnEnable per object, Start before an object's first Update, FixedUpdate before
  Update, `yield return null` coroutines after all Updates, LateUpdate after that (manual, Order of execution).
- Mathf.SmoothDamp: the spring-damper approximation from Game Programming Gems 4 ch. 1.10 that the
  scripting reference names, with smoothTime clamped to 0.0001, maxSpeed limiting the distance handled at
  once, and a stop at the target instead of overshooting.
Our reading, not stated on those pages: the sign conventions used for the axis checks (left-handed, +Y up,
+Z forward, so yaw 90 turns forward into +X); the exact overshoot guard; the default fixedDeltaTime of 0.02 s
(the Time settings default, not given on the pages we opened). Unity itself is untested here.

Usage:
  python3 unitymodel.py --selftest [--out unity.png]
"""
import argparse
import math
import os
import sys
from fractions import Fraction as F


# ---- rotations ---------------------------------------------------------------------------------------------
def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return [[1, 0, 0], [0, c, -s], [0, s, c]]


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def apply(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


def euler(x, y, z, order='ZXY'):
    """Rotation matrix for Euler angles in degrees. order lists the axes in the order they are applied to a
    vector; Unity's is ZXY (Z first)."""
    r = {'X': _rx(math.radians(x)), 'Y': _ry(math.radians(y)), 'Z': _rz(math.radians(z))}
    m = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for ax in order:            # the first axis applied ends up rightmost in the product
        m = _mul(r[ax], m)
    return m


def close(a, b, eps=1e-9):
    return all(abs(p - q) < eps for p, q in zip(a, b))


def mclose(a, b, eps=1e-9):
    return all(close(ra, rb, eps) for ra, rb in zip(a, b))


# ---- time ---------------------------------------------------------------------------------------------------
class Clock:
    """Unity-style frame clock with exact fractions so counts don't depend on float rounding."""

    def __init__(self, fixed=F(1, 50), max_delta=F(1, 3)):
        self.fixed, self.max_delta = fixed, max_delta
        self.time = F(0)            # Time.time (capped)
        self.unscaled = F(0)        # Time.unscaledTime (real)
        self.fixed_time = F(0)      # Time.fixedTime

    def frame(self, real_dt):
        """Advance one frame; returns (deltaTime, number of FixedUpdate calls run this frame)."""
        real_dt = F(real_dt)
        dt = min(real_dt, self.max_delta)
        self.unscaled += real_dt
        self.time += dt
        n = 0
        while self.time - self.fixed_time >= self.fixed:
            self.fixed_time += self.fixed
            n += 1
        return dt, n


# ---- event order ---------------------------------------------------------------------------------------------
class Behaviour:
    def __init__(self, world, name, spawn=None):
        self.w, self.name, self.spawn, self.started, self.frames = world, name, spawn, False, 0
        self.log('Awake')
        self.log('OnEnable')

    def log(self, ev):
        self.w.trace.append(f'{self.w.frame}:{self.name}.{ev}')

    def fixed_update(self):
        self.log('FixedUpdate')

    def update(self):
        self.log('Update')
        self.frames += 1
        if self.spawn and self.frames == 1:        # Instantiate from Update on its first frame
            self.w.add(Behaviour(self.w, self.spawn))
            self.w.coroutines.append(self.name)

    def late_update(self):
        self.log('LateUpdate')


class World:
    """One frame = Start for new objects, FixedUpdate xN, Update, resumed coroutines, LateUpdate."""

    def __init__(self):
        self.objs, self.pending, self.trace, self.frame, self.coroutines = [], [], [], 0, []
        self.clock = Clock()

    def add(self, b):
        self.pending.append(b)

    def step(self, real_dt):
        self.objs += self.pending
        self.pending = []
        for b in self.objs:
            if not b.started:
                b.started = True
                b.log('Start')
        _, n = self.clock.frame(real_dt)
        for _ in range(n):
            for b in self.objs:
                b.fixed_update()
        waiting, self.coroutines = self.coroutines, []
        for b in list(self.objs):
            b.update()
        for name in waiting:    # a coroutine that yielded null last frame resumes after this frame's Updates
            self.trace.append(f'{self.frame}:{name}.coroutine')
        for b in self.objs:
            b.late_update()
        self.frame += 1


# ---- Mathf.SmoothDamp ---------------------------------------------------------------------------------------
def smooth_damp(current, target, vel, smooth_time, dt, max_speed=math.inf):
    """One step of the Game Programming Gems 4 (ch. 1.10) critically damped approximation."""
    smooth_time = max(0.0001, smooth_time)
    omega = 2.0 / smooth_time
    x = omega * dt
    decay = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)   # Taylor-style approximation of exp(-x)
    limit = max_speed * smooth_time
    change = max(-limit, min(limit, current - target))
    goal = current - change
    temp = (vel + omega * change) * dt
    vel = (vel - omega * temp) * decay
    out = goal + (change + temp) * decay
    # stop at the original target rather than pass it (our guard; the reference says it avoids overshoot)
    if (target - current > 0) == (out > target) and target != current:
        out, vel = target, 0.0
    return out, vel


def damp_series(target=10.0, smooth_time=0.3, dt=1 / 60, seconds=2.0, max_speed=math.inf, v0=0.0):
    xs, v, c = [0.0], v0, 0.0
    for _ in range(int(round(seconds / dt))):
        c, v = smooth_damp(c, target, v, smooth_time, dt, max_speed)
        xs.append(c)
    return xs


# ---- render -------------------------------------------------------------------------------------------------
def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 340
    im = Image.new('RGB', (W, H), (18, 20, 26))
    d = ImageDraw.Draw(im)
    d.text((12, 8), 'Unity model: Euler ZXY vs XYZ | fixed steps per frame | Mathf.SmoothDamp', fill=(230, 230, 230))

    # panel 1: a cube's axes rotated by Euler(40, 60, 30) in Unity order (solid) and in XYZ order (thin)
    cx, cy, s = 165, 190, 95

    def proj(p):        # simple oblique view, +Y up, +Z away
        return cx + s * (p[0] + 0.45 * p[2]), cy - s * (p[1] + 0.3 * p[2])
    cols = [(235, 80, 80), (90, 210, 110), (90, 140, 240)]
    for order, width in (('XYZ', 1), ('ZXY', 4)):
        m = euler(40, 60, 30, order)
        for i, col in enumerate(cols):
            e = [0, 0, 0]
            e[i] = 1
            d.line([proj((0, 0, 0)), proj(apply(m, e))], fill=col if width > 1 else tuple(c // 2 for c in col),
                   width=width)
    d.text((40, 300), 'Euler(40,60,30): ZXY (thick) vs XYZ (thin)', fill=(200, 200, 200))

    # panel 2: fixed updates per frame for a frame-time trace with a hitch
    x0, y0, bw = 345, 280, 9
    clk = Clock()
    trace = [1 / 120] * 12 + [1 / 30] * 12 + [1.016] + [1 / 60] * 10
    for i, dt in enumerate(trace):
        _, n = clk.frame(F(dt).limit_denominator(100000))
        d.rectangle([x0 + i * bw, y0 - 10 * n, x0 + i * bw + bw - 2, y0], fill=(240, 180, 70))
        d.rectangle([x0 + i * bw, y0 + 6, x0 + i * bw + bw - 2, y0 + 6 + min(40, dt * 600)], fill=(110, 150, 220))
    d.line([x0, y0, x0 + bw * len(trace), y0], fill=(160, 160, 160))
    d.text((x0, 50), 'FixedUpdate calls per frame (orange)', fill=(240, 180, 70))
    d.text((x0, 64), 'frame time, hitch capped at 1/3 s (blue)', fill=(110, 150, 220))

    # panel 3: SmoothDamp curves
    px, py, pw, ph = 690, 70, 290, 220
    d.rectangle([px, py, px + pw, py + ph], outline=(90, 90, 100))
    d.line([px, py + ph * 0.05, px + pw, py + ph * 0.05], fill=(80, 80, 90))
    specs = [(0.1, math.inf, (120, 220, 200)), (0.3, math.inf, (240, 200, 90)), (1.0, math.inf, (220, 110, 200)),
             (0.3, 5.0, (150, 150, 255))]
    for st, ms, col in specs:
        xs = damp_series(smooth_time=st, max_speed=ms)
        pts = [(px + pw * i / (len(xs) - 1), py + ph - ph * 0.95 * v / 10) for i, v in enumerate(xs)]
        d.line(pts, fill=col, width=2)
    d.text((px, py - 16), 'SmoothDamp 0 -> 10 over 2 s: T=0.1, 0.3, 1.0, 0.3+maxSpeed 5', fill=(200, 200, 200))
    im.save(out)


# ---- selftest -----------------------------------------------------------------------------------------------
def selftest(out):
    import numpy as np
    from PIL import Image
    res = []

    def check(name, ok, info=''):
        res.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''))

    fwd, up, right = (0, 0, 1), (0, 1, 0), (1, 0, 0)
    check('yaw 90 turns forward into +X and pitch 90 turns up into forward',
          close(apply(euler(0, 90, 0), fwd), right) and close(apply(euler(90, 0, 0), up), fwd))
    a, b = apply(euler(90, 0, 90), fwd), apply(euler(90, 0, 90, 'XYZ'), fwd)
    check('order matters: Euler(90,0,90) on forward gives down in ZXY, +X in XYZ',
          close(a, (0, -1, 0)) and close(b, right), f'ZXY {tuple(round(v, 3) for v in a)}')
    check('angles are modulo 360 (1, 361, -359 give one rotation)',
          mclose(euler(1, 0, 0), euler(361, 0, 0)) and mclose(euler(-359, 0, 0), euler(1, 0, 0)))
    check('one rotation, two Euler triples: (180,0,0) == (0,180,180)', mclose(euler(180, 0, 0), euler(0, 180, 180)))

    clk = Clock()
    n120 = [clk.frame(F(1, 120))[1] for _ in range(120)]
    clk2 = Clock()
    n30 = [clk2.frame(F(1, 30))[1] for _ in range(30)]
    check('120 fps: 0 or 1 FixedUpdate per frame, 50 in one second', set(n120) == {0, 1} and sum(n120) == 50)
    check('30 fps: 1 or 2 FixedUpdate per frame, 50 in one second', set(n30) == {1, 2} and sum(n30) == 50)
    clk3 = Clock()
    clk3.frame(F(1, 60))
    dt, n = clk3.frame(F(1016, 1000))
    bound = math.ceil(clk3.max_delta / clk3.fixed)
    check('1.016 s hitch: deltaTime capped to 1/3, time lags real time, fixed steps bounded by max/fixed',
          dt == F(1, 3) and clk3.unscaled - clk3.time == F(1016, 1000) - F(1, 3) and n <= bound,
          f'{n} fixed steps, bound {bound}')

    w = World()
    w.add(Behaviour(w, 'A', spawn='B'))
    w.add(Behaviour(w, 'C'))
    for _ in range(3):
        w.step(F(1, 30))
    t = w.trace
    ok = (t[:4] == ['0:A.Awake', '0:A.OnEnable', '0:C.Awake', '0:C.OnEnable']
          and t.index('0:A.Start') < t.index('0:A.FixedUpdate') < t.index('0:A.Update') < t.index('0:A.LateUpdate')
          and t.index('0:B.Awake') == t.index('0:A.Update') + 1
          and '0:B.Update' not in t and t.index('1:B.Start') < t.index('1:B.Update')
          and t.index('1:C.Update') < t.index('1:A.coroutine') < t.index('1:A.LateUpdate'))
    check('event order: Awake/OnEnable, Start, FixedUpdate, Update, coroutine, LateUpdate; spawned object '
          'starts next frame', ok)

    xs = damp_series()
    n_t = round(0.3 * 60)
    analytic = lambda tt: 10 * (1 - (1 + 2 / 0.3 * tt) * math.exp(-2 / 0.3 * tt))
    check('SmoothDamp from rest: monotonic, never past 10, close to the critically damped curve',
          all(b >= a for a, b in zip(xs, xs[1:])) and max(xs) <= 10 and abs(xs[n_t] - analytic(0.3)) < 0.05
          and abs(xs[3 * n_t] - analytic(0.9)) < 0.05, f'x(T)={xs[n_t]:.3f} vs {analytic(0.3):.3f}')
    lim, xs4 = damp_series(max_speed=5.0, seconds=4.0), damp_series(seconds=4.0)
    t99 = lambda s: next(i for i, v in enumerate(s) if v >= 9.9)
    v_peak = max((b - a) * 60 for a, b in zip(lim, lim[1:]))
    check('maxSpeed 5 slows the approach and caps speed', t99(lim) > t99(xs4) and v_peak <= 5.0,
          f'peak {v_peak:.2f}/s, 9.9 reached at frame {t99(lim)} vs {t99(xs4)}')
    c0, _ = smooth_damp(0.0, 10.0, 0.0, 0.0, 1 / 60)
    c1, _ = smooth_damp(0.0, 10.0, 0.0, 0.0001, 1 / 60)
    c2, v2 = smooth_damp(9.0, 10.0, 500.0, 0.3, 1 / 60)
    check('smoothTime 0 behaves as 0.0001; a fast approach stops at the target with zero velocity',
          c0 == c1 and c2 == 10.0 and v2 == 0.0)

    render(out)
    render(out + '.again.png')
    x = np.asarray(Image.open(out)).astype(float)
    same = (np.asarray(Image.open(out + '.again.png')) == np.asarray(Image.open(out))).all()
    os.remove(out + '.again.png')
    check('render is deterministic and not blank', same and x.std() > 10, f'stddev {x.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='unity.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    render(a.out)
