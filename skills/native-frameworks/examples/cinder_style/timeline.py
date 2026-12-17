#!/usr/bin/env python3
"""Cinder-style Timeline in Python: Anim values driven by tweens that a Timeline steps, written from Cinder's
Timeline / TweenBase / Tween::Options reference pages and forum answers. Our own code (Cinder is BSD-licensed;
nothing copied). Use it to plan or test tween sequences before writing the C++.

What it follows (documented):
- timeline.apply(anim, end, dur, ease) "replaces any existing tweens on the target with a new tween at the
  timeline's current time"; appendTo(anim, ...) "adds it to the end of the last tween on target", or starts at
  the current time when the target has none;
- options: delay, startFn / updateFn / finishFn, loop, pingPong (overrides loop), infinite (never complete),
  autoRemove (an item removes itself when complete), timelineEnd(offset), appendTo(other_anim, offset);
- timeline.add(fn, at_time) is a cue; step(dt) / stepTo(t); findEndTimeOf(target) gives the latest end time of
  the target's items, or the current time if none; anim.stop() removes every tween on the Anim (forum answer);
- appendPingPong() appends mirror images of all items to the end of the timeline.
Our reading where the pages are silent: a tween with no start value reads the Anim when it starts (so chains
continue from where the last tween ended); the last step of a finished tween sets the end value exactly; finishFn fires once when the end is reached,
also for an infinite() tween (which just never counts as complete).

Usage:
  python3 timeline.py --selftest [--out timeline.png]
"""
import argparse
import math
import sys


# ---- easing (standard formulas) --------------------------------------------------------------------------
def ease_none(t): return t
def ease_in_quad(t): return t * t
def ease_out_quad(t): return 1 - (1 - t) * (1 - t)
def ease_in_out_quad(t): return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2
def ease_out_back(t, s=1.70158): return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


class Anim:
    def __init__(self, value=0.0, name=''):
        self.value, self.name, self.timeline = value, name, None

    def __call__(self):
        return self.value

    def stop(self):                                     # removes any/all tweens applied to this Anim
        if self.timeline:
            self.timeline.remove_target(self)


class Item:
    def __init__(self, tl, target, start, dur):
        self.tl, self.target, self.start, self.dur = tl, target, start, dur
        self.loop = self.pingpong = self.infinite = False
        self.auto_remove = tl.default_auto_remove
        self.started = self.complete = self.reached_end = False

    @property
    def end(self):
        return self.start + self.dur

    def local(self, t):
        u = (t - self.start) / self.dur if self.dur > 0 else 1.0
        if self.pingpong:
            u = u % 2.0
            return 2 - u if u > 1 else u
        if self.loop:
            return u % 1.0
        return min(u, 1.0)

    def repeats(self):
        return self.loop or self.pingpong


class Tween(Item):
    def __init__(self, tl, anim, start_value, end_value, start, dur, ease):
        super().__init__(tl, anim, start, dur)
        self.v0, self.v1, self.ease = start_value, end_value, ease
        self.start_fn = self.update_fn = self.finish_fn = None

    def step_to(self, t):
        if t < self.start or (self.reached_end and not self.repeats()):
            return
        if not self.started:
            self.started = True
            if self.v0 is None:                          # our reading: read the Anim when the tween starts
                self.v0 = self.target.value
            if self.start_fn:
                self.start_fn()
        u = self.local(t)
        self.target.value = self.v0 + (self.v1 - self.v0) * self.ease(u)
        if self.update_fn:
            self.update_fn()
        if t >= self.end and not self.repeats() and not self.reached_end:
            self.reached_end = True                      # our reading: finishFn once, infinite or not
            self.target.value = self.v1
            self.complete = not self.infinite
            if self.finish_fn:
                self.finish_fn()


class Cue(Item):
    def __init__(self, tl, fn, at):
        super().__init__(tl, None, at, 0.0)
        self.fn = fn

    def step_to(self, t):
        if t >= self.start and not self.complete:
            self.complete = True
            self.fn()


class Options:
    def __init__(self, tween):
        self.t = tween

    def delay(self, d):
        self.t.start += d; return self

    def start_fn(self, f):
        self.t.start_fn = f; return self

    def update_fn(self, f):
        self.t.update_fn = f; return self

    def finish_fn(self, f):
        self.t.finish_fn = f; return self

    def loop(self, on=True):
        self.t.loop = on; return self

    def ping_pong(self, on=True):
        self.t.pingpong = on; return self

    def infinite(self, on=True):
        self.t.infinite = on; return self

    def auto_remove(self, on=True):
        self.t.auto_remove = on; return self

    def timeline_end(self, offset=0.0):
        others = [i for i in self.t.tl.items if i is not self.t]
        self.t.start = max([i.end for i in others], default=self.t.tl.time) + offset; return self

    def append_to(self, other, offset=0.0):
        self.t.start = self.t.tl.find_end_time_of(other, exclude=self.t) + offset; return self


class Timeline:
    def __init__(self):
        self.time, self.items, self.default_auto_remove = 0.0, [], True

    def _tween(self, anim, a, b, dur, ease):
        anim.timeline = self
        start_value, end_value = (None, a) if b is None else (a, b)
        return Tween(self, anim, start_value, end_value, self.time, dur, ease)

    def apply(self, anim, a, b=None, dur=1.0, ease=ease_none):
        self.remove_target(anim)
        tw = self._tween(anim, a, b, dur, ease)
        self.items.append(tw)
        return Options(tw)

    def append_to(self, anim, a, b=None, dur=1.0, ease=ease_none):
        tw = self._tween(anim, a, b, dur, ease)
        tw.start = self.find_end_time_of(anim)
        self.items.append(tw)
        return Options(tw)

    def add(self, fn, at):
        c = Cue(self, fn, at)
        self.items.append(c)
        return c

    def find_end_time_of(self, target, exclude=None):
        ends = [i.end for i in self.items if i.target is target and i is not exclude]
        return max(ends) if ends else self.time

    def remove_target(self, target):
        self.items = [i for i in self.items if i.target is not target]

    def append_ping_pong(self):
        end = max([i.end for i in self.items], default=self.time)
        known = {}                                      # a chained tween with no start value starts where the
        for it in sorted([i for i in self.items if isinstance(i, Tween)], key=lambda i: i.start):
            v0 = it.v0 if it.v0 is not None else known.get(id(it.target), it.target.value)
            known[id(it.target)] = it.v1                # previous tween on the same Anim ended
            m = Tween(self, it.target, it.v1, v0, end + (end - it.end), it.dur, lambda u, e=it.ease: 1 - e(1 - u))
            self.items.append(m)

    def step_to(self, t):
        self.time = t
        for it in sorted(list(self.items), key=lambda i: i.start):
            it.step_to(t)
        self.items = [i for i in self.items if not (i.complete and i.auto_remove)]

    def step(self, dt):
        self.step_to(self.time + dt)


def run(tl, until, fps=60):
    n = int(round(until * fps))
    base = tl.time
    for k in range(1, n + 1):
        tl.step_to(base + k / fps)


# ---- demo ------------------------------------------------------------------------------------------------
def demo_tracks(fps=60, seconds=4.0):
    tl = Timeline()
    x, y, r = Anim(0.1, 'x'), Anim(0.5, 'y'), Anim(0.02, 'r')
    tl.append_to(x, 0.9, dur=1.0, ease=ease_in_out_quad)
    tl.append_to(x, 0.5, dur=0.8, ease=ease_out_back)
    tl.append_to(y, 0.2, dur=0.6, ease=ease_out_quad).append_to(x, -0.4)
    tl.append_to(y, 0.8, dur=1.2, ease=ease_in_out_quad)
    tl.apply(r, 0.02, 0.06, dur=0.5, ease=ease_in_out_quad).ping_pong().delay(0.25)
    cues = []
    tl.add(lambda: cues.append(round(tl.time, 4)), 2.0)
    path = []
    for k in range(int(seconds * fps) + 1):
        tl.step_to(k / fps)
        path.append((tl.time, x(), y(), r()))
    return path, cues


def render(path_png):
    from PIL import Image, ImageDraw
    W, H = 960, 300
    img = Image.new('RGB', (W, H), (14, 14, 20))
    d = ImageDraw.Draw(img)
    path, cues = demo_tracks()
    # left: x(t), y(t), r(t) curves
    L = 460
    d.rectangle([10, 10, L, H - 10], outline=(60, 60, 72))
    T = path[-1][0]
    for idx, col, scale in [(1, (255, 140, 90), 1.0), (2, (90, 200, 255), 1.0), (3, (150, 255, 140), 10.0)]:
        pts = [(14 + p[0] / T * (L - 18), H - 14 - min(1.0, max(0.0, p[idx] * scale)) * (H - 28)) for p in path]
        d.line(pts, fill=col, width=2)
    for c in cues:
        cx = 14 + c / T * (L - 18)
        d.line([(cx, 14), (cx, H - 14)], fill=(200, 200, 90), width=1)
    # right: the dot's path, radius from r
    ox, ow = L + 20, W - L - 30
    d.rectangle([ox, 10, ox + ow, H - 10], outline=(60, 60, 72))
    for k, (t, x, y, r) in enumerate(path[::6]):
        a = k / (len(path) / 6)
        px, py, pr = ox + x * ow, 10 + y * (H - 20), r * ow
        col = (int(90 + 165 * a), int(120 + 60 * a), 255)
        d.ellipse([px - pr, py - pr, px + pr, py + pr], outline=col)
    img.save(path_png)
    return img


def selftest(out):
    res = []

    def ok(name, cond, info=''):
        res.append(bool(cond))
        print(('PASS ' if cond else 'FAIL ') + name + (f' ({info})' if info else ''))

    # 1 apply replaces existing tweens and starts from the current value at the current time
    tl, a = Timeline(), Anim(0.0)
    tl.apply(a, 10.0, dur=2.0)
    run(tl, 0.5)
    mid = a()
    tl.apply(a, 0.0, dur=1.0)
    n = len([i for i in tl.items if i.target is a])
    run(tl, 1.0)
    ok('apply replaces the running tween; the new one starts from the current value', n == 1 and abs(mid - 2.5) < 1e-9
       and a() == 0.0, f'value at 0.5 s {mid}, tweens on target {n}')
    # 2 appendTo chains; 3 appendTo with nothing starts now
    tl, a = Timeline(), Anim(0.0)
    tl.time = 3.0
    t1 = tl.append_to(a, 1.0, dur=1.0).t
    t2 = tl.append_to(a, 3.0, dur=2.0).t
    t3 = tl.append_to(a, 0.0, dur=0.5).t
    vals = []
    for t in (4.0, 6.0, 6.5):
        tl.step_to(t)
        vals.append(a())
    ok('appendTo chains end to end, the first starting at the current time (3 s)',
       (t1.start, t2.start, t3.start) == (3.0, 4.0, 6.0) and vals == [1.0, 3.0, 0.0], f'starts {t1.start}, {t2.start}, {t3.start}; values {vals}')
    # 4 delay and callbacks
    tl, a = Timeline(), Anim(0.0)
    ev = []
    tl.apply(a, 1.0, dur=0.5).delay(0.25).start_fn(lambda: ev.append(('start', tl.time))) \
        .update_fn(lambda: ev.append('u')).finish_fn(lambda: ev.append(('finish', tl.time)))
    run(tl, 1.0, fps=20)
    starts = [e for e in ev if isinstance(e, tuple) and e[0] == 'start']
    fin = [e for e in ev if isinstance(e, tuple) and e[0] == 'finish']
    ups = ev.count('u')
    ok('delay 0.25: startFn once at 0.25, finishFn once at 0.75, updateFn on each step between',
       starts == [('start', 0.25)] and fin == [('finish', 0.75)] and ups == 11, f'{len(starts)} start, {len(fin)} finish, {ups} updates at 20 fps')
    # 5 Options.appendTo another anim with an offset; timelineEnd
    tl, a, b, c = Timeline(), Anim(0.0), Anim(0.0), Anim(0.0)
    tl.apply(a, 1.0, dur=2.0)
    tb = tl.apply(b, 1.0, dur=1.0).append_to(a, -0.5).t
    tc = tl.apply(c, 1.0, dur=1.0).timeline_end(0.25).t
    ok('appendTo(a, -0.5) starts 0.5 s before a ends; timelineEnd(0.25) starts after everything else',
       tb.start == 1.5 and tc.start == 2.75, f'b starts {tb.start}, c starts {tc.start}')
    # 6 loop and pingPong (pingPong wins over loop)
    tl, a, b = Timeline(), Anim(0.0), Anim(0.0)
    tl.apply(a, 0.0, 4.0, dur=1.0).loop()
    tl.apply(b, 0.0, 4.0, dur=1.0).loop().ping_pong()
    tl.step_to(2.25)
    la, pa = a(), b()
    tl.step_to(1.25)
    pb = b()
    ok('loop at 2.25 s gives the 0.25 value; pingPong (set with loop) at 1.25 s gives the 0.75 value',
       abs(la - 1.0) < 1e-12 and abs(pb - 3.0) < 1e-12 and abs(pa - 1.0) < 1e-12, f'loop {la}, pingpong {pb}, {pa}')
    # 7 autoRemove, infinite
    tl, a, b, c = Timeline(), Anim(0.0), Anim(0.0), Anim(0.0)
    tl.apply(a, 1.0, dur=0.5)
    tl.apply(b, 1.0, dur=0.5).auto_remove(False)
    ti = tl.apply(c, 1.0, dur=0.5).infinite().t
    run(tl, 1.0)
    left = sorted(i.target is b and 'b' or i.target is c and 'c' or 'a' for i in tl.items)
    ok('a finished tween removes itself; autoRemove(false) stays; infinite never completes',
       left == ['b', 'c'] and not ti.complete and c() == 1.0, f'left on timeline: {left}')
    # 8 cue fires once
    tl, hits = Timeline(), []
    tl.add(lambda: hits.append(tl.time), 0.5)
    run(tl, 2.0, fps=10)
    ok('a cue added at 0.5 s fires once, on the first step past it', hits == [0.5] and not tl.items, f'{hits}')
    # 9 Anim.stop and findEndTimeOf
    tl, a = Timeline(), Anim(0.0)
    tl.time = 1.0
    tl.append_to(a, 1.0, dur=2.0)
    e1 = tl.find_end_time_of(a)
    a.stop()
    e2 = tl.find_end_time_of(a)
    run(tl, 1.0)
    ok('findEndTimeOf gives the last end (3 s); after anim.stop() it gives the current time and the value stays',
       e1 == 3.0 and e2 == 1.0 and a() == 0.0, f'{e1}, {e2}, value {a()}')
    # 10 appendPingPong mirrors the sequence back to the start value
    tl, a = Timeline(), Anim(0.0)
    tl.append_to(a, 1.0, dur=1.0, ease=ease_in_quad)
    tl.append_to(a, 3.0, dur=1.0)
    tl.append_ping_pong()
    samples = {}
    for t in (0.5, 1.5, 2.5, 3.5, 4.0):
        tl.step_to(t)
        samples[t] = round(a(), 6)
    ok('appendPingPong plays the sequence backwards: value at 4 - t equals value at t, ending at 0',
       samples[2.5] == samples[1.5] and samples[3.5] == samples[0.5] and samples[4.0] == 0.0, str(samples))
    # 11 render
    from PIL import Image
    import numpy as np
    render(out)
    path, cues = demo_tracks()
    x_end = [p for p in path if abs(p[0] - 1.8) < 1e-9][0][1]
    img = np.asarray(Image.open(out)).astype(float)
    render(out + '.again.png')
    same = (np.asarray(Image.open(out + '.again.png')) == img).all()
    import os
    os.remove(out + '.again.png')
    ok('demo: x ends its 2-tween chain at 0.5 at 1.8 s, the cue fires at 2 s; render repeats and is not blank',
       abs(x_end - 0.5) < 1e-9 and cues == [2.0] and same and img.std() > 10, f'stddev {img.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='timeline.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    render(a.out)
    print(a.out)
