#!/usr/bin/env python3
"""C4 (iOS creative coding in Swift) modelled in Python: its math helpers, shape constructors and
ViewAnimation / ViewAnimationSequence / ViewAnimationGroup timing, re-implemented from a reading of the
MIT-licensed C4iOS source (3.0.1, last commit 2018-09-24) so the behaviour can be checked without iOS.
Our own code, nothing copied.

Findings it makes runnable (from the source + Apple's documented option values):
- RegularPolygon's `sides` / `phase` setters rebuild the path with radius = width / 2. The width is the
  bounding-box width, which equals 2 * radius only when a vertex and its opposite lie on the x axis, so a
  pentagon (or a phase-rotated hexagon) shrinks every time a setter runs.
- Shapes are positioned by their bounding box (`adjustToFitPath`, then `center = center`), so a pentagon's
  circumcentre sits off the point you passed.
- `curve = .easeInOut` builds UIView options `[.curveEaseIn, .curveEaseOut]`; the curve field is two bits
  (EaseInOut 0, EaseIn 0x10000, EaseOut 0x20000, Linear 0x30000), so the union is `.curveLinear`. View
  properties (center, frame) then animate linearly while layer properties set in the same block use the
  CATransaction timing function (ease-in-ease-out).
- `autoreverses` adds `.autoreverse` without `.repeat` when repeatCount is 0; Apple documents autoreverse as
  needing repeat.
- `random(below:)` is `abs(random()) % below`; `abs(Int.min)` overflows (traps in Swift) for that one value.
- A sequence or group ignores animate() while it is running; completion events are posted asynchronously on
  the main queue, so each step of a sequence starts one run-loop hop after the previous completion.
Our reading where the source leaves it to UIKit: a finite repeatCount n completes after n cycles (two
passes each with autoreverse); repeats = true never completes. The ease curves use the CSS named cubic
Béziers, which Core Animation's names are commonly taken to match (not confirmed on an Apple page).

Usage:
  python3 c4model.py --selftest [--out c4.png]
"""
import argparse
import heapq
import math
import sys

INT_MIN, INT_MAX = -2 ** 63, 2 ** 63 - 1


# ---- Math.swift -------------------------------------------------------------------------------------------
def clamp(val, lo, hi):
    assert lo < hi, 'min has to be less than max'
    return lo if val < lo else hi if val > hi else val


def lerp(a, b, at):
    return a + (b - a) * at


def map_range(val, frm, to):                          # no clamping: extrapolates outside `frm`
    return lerp(to[0], to[1], (val - frm[0]) / (frm[1] - frm[0]))


def swift_abs(x):
    if x == INT_MIN:
        raise OverflowError('abs(Int.min) overflows')
    return abs(x)


def random_below(raw, below):                         # raw = the 64-bit value arc4random_buf produced
    return swift_abs(raw) % below


# ---- shapes -----------------------------------------------------------------------------------------------
def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def place(pts, center):
    """adjustToFitPath + center = ...: the bounding box centre lands on `center`."""
    x0, y0, x1, y1 = bbox(pts)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return [(x - cx + center[0], y - cy + center[1]) for x, y in pts]


def regular_polygon_points(radius, sides, phase):
    d = 2 * math.pi / sides
    return [(radius * math.cos(phase + d * i), radius * math.sin(phase + d * i)) for i in range(sides)]


class RegularPolygon:
    def __init__(self, center, radius=50.0, sides=6, phase=0.0):
        self._sides, self._phase, self.center = sides, phase, center
        self.local = regular_polygon_points(radius, sides, phase)
        self.points = place(self.local, center)

    @property
    def width(self):
        x0, _, x1, _ = bbox(self.points)
        return x1 - x0

    def _update(self):                                 # updatePath(): radius = width / 2
        self.__init__(self.center, self.width / 2.0, self._sides, self._phase)

    @property
    def sides(self):
        return self._sides

    @sides.setter
    def sides(self, v):
        assert v > 0
        self._sides = v
        self._update()

    @property
    def phase(self):
        return self._phase

    @phase.setter
    def phase(self, v):
        self._phase = v
        self._update()

    @property
    def radius(self):
        return math.hypot(*self.local[0])


def star_points(point_count, inner, outer):
    wedge = 2 * math.pi / point_count
    angle = math.pi / point_count - math.pi
    pts = []
    for i in range(point_count * 2):
        angle += wedge / 2
        r = inner if i % 2 else outer
        pts.append((r * math.cos(angle), r * math.sin(angle)))
    return pts


def wedge_points(radius, start, end, steps=48):
    pts = [(radius * math.cos(start + (end - start) * k / steps), radius * math.sin(start + (end - start) * k / steps))
           for k in range(steps + 1)]
    return pts + [(0.0, 0.0)]


# ---- curves and options -------------------------------------------------------------------------------------
CURVE_BITS = {'easeInOut': 0x00000, 'easeIn': 0x10000, 'easeOut': 0x20000, 'linear': 0x30000}
BEGIN_FROM_CURRENT, REPEAT, AUTOREVERSE = 4, 8, 16
CSS = {'linear': None, 'easeIn': (0.42, 0, 1, 1), 'easeOut': (0, 0, 0.58, 1), 'easeInOut': (0.42, 0, 0.58, 1)}


def cubic_bezier(p, x):
    if p is None:
        return x
    x1, y1, x2, y2 = p

    def bx(t): return 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3
    def by(t): return 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if bx(mid) < x else (lo, mid)
    return by((lo + hi) / 2)


def c4_options(curve, autoreverses=False, repeat_count=0.0):
    """ViewAnimation.options as C4 builds it."""
    o = BEGIN_FROM_CURRENT
    if curve == 'easeInOut':
        o |= CURVE_BITS['easeIn'] | CURVE_BITS['easeOut']
    else:
        o |= CURVE_BITS[curve]
    if autoreverses:
        o |= AUTOREVERSE
    if repeat_count > 0:
        o |= REPEAT
    return o


def curve_of(options):
    bits = options & 0x30000
    return next(k for k, v in CURVE_BITS.items() if v == bits)


# ---- animations on a simulated main run loop ----------------------------------------------------------------
class Loop:
    def __init__(self):
        self.q, self.now, self.seq = [], 0.0, 0

    def at(self, t, fn):
        self.seq += 1
        heapq.heappush(self.q, (t, self.seq, fn))

    def async_(self, fn):                              # DispatchQueue.main.async: same time, later turn
        self.at(self.now, fn)

    def run(self, until):
        while self.q and self.q[0][0] <= until:
            t, _, fn = heapq.heappop(self.q)
            self.now = t
            fn()
        self.now = until


class Animation:
    def __init__(self, loop):
        self.loop, self.observers, self.duration, self.curve = loop, [], 1.0, 'easeInOut'
        self.autoreverses, self.repeat_count = False, 0.0

    @property
    def repeats(self):
        return self.repeat_count > 0

    @repeats.setter
    def repeats(self, v):
        self.repeat_count = sys.float_info.max if v else 0

    def add_completion_observer(self, fn):
        self.observers.append(fn)
        return fn

    def remove_completion_observer(self, fn):
        if fn in self.observers:
            self.observers.remove(fn)

    def post_completed(self):
        self.loop.async_(lambda: [f() for f in list(self.observers)])


class ViewAnimation(Animation):
    def __init__(self, loop, duration, name='', delay=0.0, log=None):
        super().__init__(loop)
        self.duration, self.name, self.delay, self.log = duration, name, delay, log if log is not None else []

    def animate(self):
        def begin():
            self.log.append(('start', self.name, round(self.loop.now, 9)))
            if self.repeat_count >= sys.float_info.max:
                return                                   # our reading: repeats forever, never completes
            cycles = max(1.0, self.repeat_count) * (2 if self.autoreverses else 1)

            def done():
                self.log.append(('end', self.name, round(self.loop.now, 9)))
                self.post_completed()
            self.loop.at(self.loop.now + self.duration * cycles, done)
        self.loop.at(self.loop.now + self.delay, begin)


class ViewAnimationSequence(Animation):
    def __init__(self, loop, animations):
        super().__init__(loop)
        self.animations, self.index, self.current = animations, -1, None

    def animate(self):
        if self.index != -1:
            return
        self._next()

    def _next(self):
        if self.current is not None:
            self.animations[self.index].remove_completion_observer(self.current)
            self.current = None
        self.index += 1
        if self.index >= len(self.animations) and self.repeats:
            self.index = 0
        if self.index >= len(self.animations):
            self.index = -1
            self.post_completed()
            return
        a = self.animations[self.index]
        self.current = a.add_completion_observer(self._next)
        a.animate()


class ViewAnimationGroup(Animation):
    def __init__(self, loop, animations):
        super().__init__(loop)
        self.animations, self.obs, self.completed = animations, [], [False] * len(animations)

    def animate(self):
        if self.obs:
            return
        for i, a in enumerate(self.animations):
            self.obs.append(a.add_completion_observer(lambda i=i: self._done(i)))
            a.animate()

    def _done(self, i):
        self.animations[i].remove_completion_observer(self.obs[i])
        self.completed[i] = True
        if all(self.completed):
            self.obs = []
            self.completed = [False] * len(self.animations)
            self.post_completed()


# ---- render --------------------------------------------------------------------------------------------------
def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 320
    img = Image.new('RGB', (W, H), (245, 244, 240))
    d = ImageDraw.Draw(img)
    blue = (50, 100, 200)                              # C4's default fill is a blue
    # shapes, each placed so its bounding-box centre is the marked point
    shapes = [
        (place(regular_polygon_points(50, 6, 0), (80, 90)), 'hexagon'),
        (place(regular_polygon_points(50, 5, 0), (200, 90)), 'pentagon'),
        (place(star_points(5, 22, 50), (320, 90)), 'star'),
        (place(wedge_points(50, 0, 2.2), (440, 90)), 'wedge'),
    ]
    for pts, _ in shapes:
        d.polygon(pts, fill=blue)
    for x in (80, 200, 320, 440):
        d.line([(x - 5, 90), (x + 5, 90)], fill=(230, 60, 60), width=2)
        d.line([(x, 85), (x, 95)], fill=(230, 60, 60), width=2)
    # shrinking pentagon: radius after each setter call
    p = RegularPolygon((0, 0), 50, 5)
    radii = [p.radius]
    for _ in range(5):
        p.sides = 5
        radii.append(p.radius)
    for k, r in enumerate(radii):
        cx = 50 + k * 85
        pts = place(regular_polygon_points(r * 0.8, 5, 0), (cx, 240))
        d.polygon(pts, outline=blue, width=2)
    # right: view property (linear) vs layer property (ease-in-out) for curve = .easeInOut
    x0, x1, y0, y1 = 560, 980, 290, 30
    d.rectangle([x0, y1, x1, y0], outline=(180, 180, 180))
    vc = curve_of(c4_options('easeInOut'))
    for name, col in ((vc, (230, 90, 60)), ('easeInOut', (40, 150, 90))):
        pts = [(x0 + (x1 - x0) * k / 100, y0 - (y0 - y1) * cubic_bezier(CSS[name], k / 100)) for k in range(101)]
        d.line(pts, fill=col, width=3)
    img.save(out)


def selftest(out):
    res = []

    def ok(name, cond, info=''):
        res.append(bool(cond))
        print(('PASS ' if cond else 'FAIL ') + name + (f' ({info})' if info else ''))

    # 1 math
    try:
        clamp(1, 2, 2); eq = 'no assert'
    except AssertionError:
        eq = 'assert'
    ok('map(5, 0..10, 100..200) = 150 and map extrapolates (20 -> 300); clamp asserts when min == max',
       map_range(5, (0, 10), (100, 200)) == 150 and map_range(20, (0, 10), (100, 200)) == 300 and eq == 'assert')
    # 2 random(below:)
    try:
        random_below(INT_MIN, 6); trap = False
    except OverflowError:
        trap = True
    ok('random(below:) works for Int.max and -Int.max but abs overflows for the one value Int.min',
       random_below(INT_MAX, 6) == INT_MAX % 6 and random_below(-INT_MAX, 6) == INT_MAX % 6 and trap)
    # 3 placement by bounding box
    hexa = place(regular_polygon_points(50, 6, 0), (0, 0))
    pent = place(regular_polygon_points(50, 5, 0), (0, 0))
    hex_c = sum(p[0] for p in hexa) / 6
    pent_c = sum(p[0] for p in pent) / 5
    ok('a hexagon\'s circumcentre lands on the centre you pass; a pentagon\'s sits 4.77 px off (bounding box)',
       abs(hex_c) < 1e-9 and abs(pent_c - (-50 * (1 - math.cos(math.radians(36))) / 2)) < 1e-9, f'{pent_c:.3f}')
    # 4 RegularPolygon setter shrinks
    p = RegularPolygon((0, 0), 50, 5)
    rs = [p.radius]
    for _ in range(3):
        p.sides = 5
        rs.append(round(p.radius, 3))
    h = RegularPolygon((0, 0), 50, 6)
    h.sides = 6
    h2 = RegularPolygon((0, 0), 50, 6, math.pi / 6)
    h2.phase = math.pi / 6
    ok('setting sides on a pentagon shrinks it each time (radius = width/2); a hexagon keeps 50, a turned one drops',
       rs[1:] == [45.225, 40.907, 37.001] and abs(h.radius - 50) < 1e-9 and abs(h2.radius - 43.301) < 1e-3,
       f'pentagon {rs}, hexagon 50 -> {h.radius:.1f}, turned hexagon -> {h2.radius:.2f}')
    # 5 star
    s = star_points(5, 20, 50)
    ang = [math.atan2(y, x) for x, y in s]
    steps = {round((ang[(i + 1) % 10] - ang[i]) % (2 * math.pi), 9) for i in range(10)}
    ok('Star: 10 points alternating 50/20, evenly 36 degrees apart, first outer point at -108 degrees',
       [round(math.hypot(*q)) for q in s] == [50, 20] * 5 and steps == {round(math.pi / 5, 9)}
       and abs(math.degrees(ang[0]) + 108) < 1e-9)
    # 6 curve bits
    o = c4_options('easeInOut')
    ok('curve .easeInOut gives UIView options with curve bits 0x30000 = .curveLinear; the other three map 1:1',
       curve_of(o) == 'linear' and all(curve_of(c4_options(c)) == c for c in ('linear', 'easeIn', 'easeOut')), hex(o))
    # 7 view vs layer property at t = 0.25
    v = cubic_bezier(CSS[curve_of(o)], 0.25)
    lay = cubic_bezier(CSS['easeInOut'], 0.25)
    ar = c4_options('linear', autoreverses=True)
    ok('at 25% of an .easeInOut animation a view property is at 0.25 but a layer property ~0.13; autoreverse without repeat',
       abs(v - 0.25) < 1e-12 and abs(lay - 0.1291) < 1e-3 and ar & AUTOREVERSE and not ar & REPEAT, f'layer {lay:.4f}')
    # 8 sequence
    loop, log = Loop(), []
    a = [ViewAnimation(loop, d, n, log=log) for d, n in ((0.5, 'A'), (1.0, 'B'), (0.25, 'C'))]
    seq = ViewAnimationSequence(loop, a)
    fin = []
    seq.add_completion_observer(lambda: fin.append(loop.now))
    seq.animate(); seq.animate()
    loop.run(10)
    starts = [(n, t) for e, n, t in log if e == 'start']
    ok('sequence: A, B, C start at 0, 0.5, 1.5 and it completes at 1.75; a second animate() while running is ignored',
       starts == [('A', 0.0), ('B', 0.5), ('C', 1.5)] and fin == [1.75], str(starts))
    # 9 group
    loop, log = Loop(), []
    g = ViewAnimationGroup(loop, [ViewAnimation(loop, d, n, log=log) for d, n in ((0.5, 'A'), (1.0, 'B'), (0.25, 'C'))])
    fin = []
    g.add_completion_observer(lambda: fin.append(loop.now))
    g.animate(); g.animate()
    loop.run(2.0)
    g.animate()
    loop.run(5.0)
    ok('group: all three start together, it completes once at 1.0 (the longest); it can run again after',
       [t for e, n, t in log if e == 'start'][:3] == [0.0, 0.0, 0.0] and fin == [1.0, 3.0], str(fin))
    # 10 delay, autoreverse, repeating sequence
    loop, log = Loop(), []
    va = ViewAnimation(loop, 0.5, 'D', delay=0.3, log=log)
    va.autoreverses = True
    va.animate()
    vr = ViewAnimation(loop, 0.5, 'R', log=log)
    vr.repeats = True
    vr.animate()
    seq = ViewAnimationSequence(loop, [ViewAnimation(loop, 1.0, f'S{k}', log=log) for k in range(2)])
    seq.repeats = True
    seq.animate()
    loop.run(5.0)
    ends = [t for e, n, t in log if e == 'end' and n == 'D']
    loops = len([1 for e, n, t in log if e == 'start' and n == 'S0'])
    ok('delay 0.3 + autoreverse 0.5 ends at 1.3; repeats = true never completes; a repeating sequence of 2 s starts its 3rd lap at 4 s',
       ends == [1.3] and not [1 for e, n, t in log if e == 'end' and n == 'R'] and loops == 3)
    # 11 render
    from PIL import Image
    import numpy as np
    import os
    render(out)
    render(out + '.again.png')
    x = np.asarray(Image.open(out)).astype(float)
    same = (np.asarray(Image.open(out + '.again.png')) == np.asarray(Image.open(out))).all()
    os.remove(out + '.again.png')
    ok('render repeats exactly and is not blank', same and x.std() > 10, f'stddev {x.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='c4.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    render(a.out)
    print(a.out)
