#!/usr/bin/env python3
"""Quartz Composer-style evaluation in Python: providers, processors and consumers, written from Apple's
Quartz Composer User Guide ("Basic Concepts") and the Custom Patch Programming Guide. Our own code; Quartz
Composer itself is deprecated and macOS-only.

Rules this follows (quoted rules from the guides, our reading where noted):
- a consumer "renders a result to a destination", executes every frame if its Enable input is true, and
  consumers run "in numerical order from lowest to highest" rendering layer; a consumer pulls data from
  processors and providers;
- a processor executes "when the output values are needed and when input values change" (and, if it uses
  time, when the time changes); nothing pulls it, nothing runs;
- a provider supplies outside data and executes "whenever data is requested of it, but at most once per frame";
- a macro patch is like a subroutine: inside it the consumers run first, lowest layer first; a macro that holds
  consumers sits in its parent's layer order like a consumer (our reading of the nesting).
- Interpolation (a processor): start, end, duration, repeat mode none / loop / mirrored loop (repeat-mode
  behaviour is our reading; the guide only says the output depends on duration and repeat mode).

Usage:
  python3 qcflow.py --selftest [--out qc.png]
"""
import argparse
import math
import sys

import numpy as np

W, H = 240, 160


class Port:
    def __init__(self, patch, name, value=None):
        self.patch, self.name, self.value, self.src = patch, name, value, None


class Patch:
    mode = 'processor'               # 'provider' | 'processor' | 'consumer'
    uses_time = False
    inputs, outputs = (), ('out',)

    def __init__(self, comp, name, layer=0, **values):
        self.comp, self.name, self.layer = comp, name, layer
        self.ins = {k: Port(self, k, values.get(k)) for k in self.inputs}
        self.outs = {k: Port(self, k) for k in self.outputs}
        self.enable = values.get('enable', True)
        self.runs = 0
        self._last_inputs, self._last_time, self._frame = None, None, -1
        comp.add(self)

    def input(self, k, t):
        p = self.ins[k]
        if p.src is None:
            return p.value
        src_patch, src_port = p.src
        src_patch.pull(t)
        return src_patch.outs[src_port].value

    def read_inputs(self, t):
        return {k: self.input(k, t) for k in self.inputs}

    def pull(self, t):
        f = self.comp.frame
        if self.mode == 'provider':
            if self._frame != f:                     # at most once per frame
                self._frame = f
                self.runs += 1
                self.execute(t, self.read_inputs(t))
            return
        vals = self.read_inputs(t)                   # processor: pull upstream first
        key = tuple(_freeze(v) for v in vals.values())
        if key != self._last_inputs or (self.uses_time and t != self._last_time):
            self._last_inputs, self._last_time = key, t
            self.runs += 1
            self.execute(t, vals)

    def execute(self, t, v):
        raise NotImplementedError


def _freeze(v):
    return tuple(v) if isinstance(v, (list, tuple, np.ndarray)) else v


def connect(src, out, dst, inp):
    dst.ins[inp].src = (src, out)


class Composition:
    """The root macro. Consumers (and macros holding consumers) run in ascending layer order."""
    def __init__(self):
        self.patches, self.frame, self.log = [], -1, []
        self.canvas = np.zeros((H, W, 3))

    def add(self, p):
        self.patches.append(p)

    def consumers(self):
        return sorted([p for p in self.patches if p.mode == 'consumer'], key=lambda p: p.layer)

    def render(self, t):
        self.frame += 1
        for c in self.consumers():
            c.run_consumer(t)
        return self.canvas


class Consumer(Patch):
    mode = 'consumer'

    def run_consumer(self, t):
        if not self.enable:
            return
        self.runs += 1
        self.comp.log.append(self.name)
        self.execute(t, self.read_inputs(t))


class Macro(Consumer):
    """A macro patch holding its own patches; its consumers run lowest layer first when it runs."""
    inputs, outputs = (), ()

    def __init__(self, comp, name, layer=0):
        super().__init__(comp, name, layer)
        self.inner = Composition()
        self.inner.canvas = comp.canvas
        self.inner.log = comp.log

    def execute(self, t, v):
        self.comp.log.pop()                          # the macro itself draws nothing
        self.inner.frame = self.comp.frame
        for c in self.inner.consumers():
            c.run_consumer(t)


# ---- patches -------------------------------------------------------------------------------------------
class Clear(Consumer):
    inputs, outputs = ('color',), ()

    def execute(self, t, v):
        self.comp.canvas[:] = v['color']


class Sprite(Consumer):
    inputs, outputs = ('x', 'y', 'size', 'color'), ()

    def execute(self, t, v):
        yy, xx = np.mgrid[0:H, 0:W]
        cx, cy, s = (v['x'] + 1) / 2 * W, (1 - (v['y'] + 1) / 2) * H, v['size'] * W / 2
        m = (np.abs(xx - cx) <= s / 2) & (np.abs(yy - cy) <= s / 2)
        self.comp.canvas[m] = v['color']


class Disc(Consumer):
    inputs, outputs = ('x', 'y', 'r', 'color'), ()

    def execute(self, t, v):
        yy, xx = np.mgrid[0:H, 0:W]
        cx, cy, r = (v['x'] + 1) / 2 * W, (1 - (v['y'] + 1) / 2) * H, v['r'] * W / 2
        m = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
        a = 0.75
        self.comp.canvas[m] = self.comp.canvas[m] * (1 - a) + np.array(v['color']) * a


class Mouse(Patch):                                  # a provider: outside data
    mode = 'provider'
    inputs, outputs = (), ('x', 'y')

    def execute(self, t, v):
        x, y = self.comp.mouse(self.comp.frame)
        self.outs['x'].value, self.outs['y'].value = x, y


class LFO(Patch):
    uses_time = True
    inputs, outputs = ('period', 'amp', 'phase'), ('out',)

    def execute(self, t, v):
        self.outs['out'].value = v['amp'] * math.sin(2 * math.pi * (t / v['period'] + v['phase']))


class Multiply(Patch):
    inputs = ('a', 'b')

    def execute(self, t, v):
        self.outs['out'].value = v['a'] * v['b']


class Interpolation(Patch):
    uses_time = True
    inputs = ('start', 'end', 'duration', 'repeat')

    def execute(self, t, v):
        d, u = v['duration'], t / v['duration']
        if v['repeat'] == 'loop':
            u = u % 1.0
        elif v['repeat'] == 'mirrored':
            u = u % 2.0
            u = 2 - u if u > 1 else u
        else:
            u = min(u, 1.0)
        self.outs['out'].value = v['start'] + (v['end'] - v['start']) * u


# ---- demo composition ----------------------------------------------------------------------------------
def demo():
    c = Composition()
    c.mouse = lambda f: (0.6 * math.cos(f * 0.35), 0.5 * math.sin(f * 0.5))
    Clear(c, 'clear', 1, color=(0.06, 0.06, 0.09))
    lfo = LFO(c, 'lfo', period=2.0, amp=0.7, phase=0.0)
    grow = Interpolation(c, 'grow', start=0.08, end=0.3, duration=1.0, repeat='mirrored')
    sp = Sprite(c, 'sprite', 2, y=0.0, color=(0.95, 0.45, 0.3))
    connect(lfo, 'out', sp, 'x')
    connect(grow, 'out', sp, 'size')
    mouse = Mouse(c, 'mouse')
    m = Macro(c, 'lighting', 3)
    for k, (dx, col) in enumerate([(0.0, (0.3, 0.8, 1.0)), (0.0, (0.6, 1.0, 0.5))]):
        d = Disc(m.inner, f'disc{k}', k + 1, r=0.12 - 0.05 * k, color=col)
        connect(mouse, 'x', d, 'x')
        connect(mouse, 'y', d, 'y')
    return c


def strip(path=None, times=(0.0, 0.4, 0.9, 1.5)):
    from PIL import Image
    c = demo()
    tiles = []
    for t in times:
        tiles.append((np.clip(c.render(t), 0, 1) * 255).astype(np.uint8).copy())
    img = np.concatenate([np.pad(a, ((0, 0), (0, 4), (0, 0))) for a in tiles], axis=1)[:, :-4]
    if path:
        Image.fromarray(img).save(path)
    return img


def selftest(out):
    res = []

    def ok(name, cond, info=''):
        res.append(bool(cond))
        print(('PASS ' if cond else 'FAIL ') + name + (f' ({info})' if info else ''))

    # 1 consumers run in ascending layer order, whatever order they were added in
    c = Composition()
    for name, layer in [('c', 3), ('a', 1), ('b', 2)]:
        Clear(c, name, layer, color=(0, 0, 0))
    c.render(0.0)
    ok('consumers run lowest layer first, not in the order added', c.log == ['a', 'b', 'c'], ','.join(c.log))

    # 2 Clear below Sprite keeps the sprite; Clear above it wipes it
    def clear_sprite(cl, sl):
        c = Composition()
        Clear(c, 'clear', cl, color=(0.1, 0.1, 0.1))
        Sprite(c, 'sprite', sl, x=0.0, y=0.0, size=0.4, color=(1.0, 0.0, 0.0))
        return (c.render(0.0)[..., 0] > 0.5).sum()
    a, b = clear_sprite(1, 2), clear_sprite(2, 1)
    ok('Clear at layer 1 then Sprite at 2 shows the sprite; swapped layers leave only the clear colour',
       a > 1000 and b == 0, f'red pixels {a} vs {b}')

    # 3 a provider pulled by three consumers executes once per frame
    c = Composition()
    c.mouse = lambda f: (0.1 * f, 0.0)
    mouse = Mouse(c, 'mouse')
    for k in range(3):
        d = Disc(c, f'd{k}', k + 1, r=0.05, color=(1, 1, 1))
        connect(mouse, 'x', d, 'x')
        connect(mouse, 'y', d, 'y')
    for f in range(10):
        c.render(f / 60)
    ok('a provider read by 3 consumers (6 port reads) executes once per frame', mouse.runs == 10, f'{mouse.runs} runs in 10 frames')

    # 4 a processor runs only when its inputs change; 5 a time-based one runs every frame
    c = Composition()
    mul = Multiply(c, 'mul', a=0.5, b=0.4)
    lfo = LFO(c, 'lfo', period=1.0, amp=0.5, phase=0.0)
    s1 = Sprite(c, 's1', 1, y=0.0, x=0.0, color=(1, 1, 1))
    s2 = Sprite(c, 's2', 2, y=0.5, size=0.1, color=(1, 1, 1))
    connect(mul, 'out', s1, 'size')
    connect(lfo, 'out', s2, 'x')
    for f in range(30):
        if f == 20:
            mul.ins['b'].value = 0.2
        c.render(f / 30)
    ok('a processor with fixed inputs runs once in 30 frames, again when an input changes', mul.runs == 2,
       f'{mul.runs} runs')
    ok('a processor that uses time runs every frame the time changes', lfo.runs == 30, f'{lfo.runs} runs')
    c.render(29 / 30)
    ok('rendering the same time again does not re-run the time-based processor', lfo.runs == 30, f'{lfo.runs} runs')

    # 6 nothing pulls it, nothing runs
    c = Composition()
    idle = LFO(c, 'idle', period=1.0, amp=1.0, phase=0.0)              # not connected
    feed = LFO(c, 'feed', period=1.0, amp=1.0, phase=0.0)
    off = Sprite(c, 'off', 1, y=0.0, size=0.1, color=(1, 1, 1), enable=False)
    connect(feed, 'out', off, 'x')
    for f in range(12):
        if f == 6:
            off.enable = True
        c.render(f / 12)
    ok('an unconnected processor never runs; one feeding a disabled consumer runs only once it is enabled',
       idle.runs == 0 and feed.runs == 6 and off.runs == 6, f'idle {idle.runs}, feed {feed.runs}, consumer {off.runs}')

    # 7 a macro sits in its parent's layer order and runs its own consumers lowest first
    c = Composition()
    Clear(c, 'root1', 1, color=(0, 0, 0))
    Clear(c, 'root3', 3, color=(0, 0, 0))
    m = Macro(c, 'macro', 2)
    Clear(m.inner, 'inner2', 2, color=(0, 0, 0))
    Clear(m.inner, 'inner1', 1, color=(0, 0, 0))
    c.render(0.0)
    ok('a macro at layer 2 runs its inner layers 1, 2 between the root layers 1 and 3',
       c.log == ['root1', 'inner1', 'inner2', 'root3'], ','.join(c.log))

    # 8 interpolation repeat modes
    c = Composition()
    vals = {}
    for mode in ('none', 'loop', 'mirrored'):
        it = Interpolation(c, mode, start=0.0, end=10.0, duration=2.0, repeat=mode)
        vals[mode] = []
        for t in (0.5, 1.5, 2.5, 3.5):
            c.frame += 1
            it.pull(t)
            vals[mode].append(round(it.outs['out'].value, 6))
    ok('Interpolation 0 to 10 over 2 s: none holds 10, loop restarts, mirrored comes back',
       vals == {'none': [2.5, 7.5, 10.0, 10.0], 'loop': [2.5, 7.5, 2.5, 7.5], 'mirrored': [2.5, 7.5, 7.5, 2.5]},
       str(vals))

    # 9 render
    a = strip(out)
    b = strip()
    ok('the demo strip repeats exactly and is not blank', (a == b).all() and a.std() > 10, f'stddev {a.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='qc_strip.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    strip(a.out)
    print(a.out)
