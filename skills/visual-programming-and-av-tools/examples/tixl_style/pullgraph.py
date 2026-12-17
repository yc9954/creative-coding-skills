#!/usr/bin/env python3
"""A small pull-evaluated operator graph that follows how TiXL (tixl3d/tixl, MIT; formerly Tooll 3) describes its
evaluation in "How TiXL works" (help.tixl.app): the graph is a DAG evaluated from the output backwards; each
output keeps its value and a dirty flag, a clean output hands back its cached value; at the start of a frame the
sources that change (animated values, playback time, live inputs) mark everything downstream of them dirty up to the
output; a multi-input pulls all children of its first input, then all of the next; an output's update mode can be
overridden so it is invalidated every frame. A context (resolution, time) travels down with the pull.
Our own code and our own operators; nothing from TiXL is used.

Usage: python3 pullgraph.py --selftest [--out frames.png]
"""
import argparse
import sys

import numpy as np


class CycleError(Exception):
    pass


class Context:
    def __init__(self, time=0.0, res=(240, 240)):
        self.time, self.res = time, res

    def with_res(self, res):
        return Context(self.time, res)


class Output:
    def __init__(self, op, name):
        self.op, self.name = op, name
        self.value, self.dirty = None, True
        self.mode = 'auto'               # 'auto' | 'always' (invalidate every frame)
        self.targets = []                # input slots fed by this output


class Input:
    def __init__(self, op, name, value=None, multi=False):
        self.op, self.name, self.const, self.multi = op, name, value, multi
        self.sources = []                # connected outputs, in order


class Op:
    inputs = {}                          # name -> default; a list default marks a multi-input
    outputs = ('Out',)
    animated = False                     # depends on playback time
    cost = 1

    def __init__(self, graph, name, **values):
        self.graph, self.name = graph, name
        self.ins = {k: Input(self, k, values.get(k, d if not isinstance(d, list) else None), isinstance(d, list))
                    for k, d in self.inputs.items()}
        unknown = set(values) - set(self.inputs)
        if unknown:
            raise ValueError(f'{name}: unknown inputs {sorted(unknown)}')
        self.outs = {k: Output(self, k) for k in self.outputs}
        self.updates = 0

    def pull(self, name, ctx):
        slot = self.ins[name]
        if slot.multi:
            return [self.graph.get(s, ctx) for s in slot.sources]
        return self.graph.get(slot.sources[0], ctx) if slot.sources else slot.const

    def set(self, name, value):          # a parameter edit in the UI
        self.ins[name].const = value
        self.graph.invalidate(self)

    def update(self, ctx):
        raise NotImplementedError


class Graph:
    def __init__(self):
        self.ops, self.log, self.frame = {}, [], 0

    def add(self, cls, name, **values):
        if name in self.ops:
            raise ValueError(f'duplicate op {name}')
        op = cls(self, name, **values)
        self.ops[name] = op
        return op

    def connect(self, src, sout, dst, din):
        s, d = self.ops[src].outs[sout], self.ops[dst].ins[din]
        if not d.multi and d.sources:
            raise ValueError(f'{dst}.{din} is already connected')
        if self._reaches(self.ops[dst], self.ops[src]):
            raise CycleError(f'{src} -> {dst} would close a loop')
        d.sources.append(s)
        s.targets.append(d)
        self.invalidate(self.ops[dst])

    def _reaches(self, a, b):           # is b downstream of (or equal to) a?
        todo, seen = [a], set()
        while todo:
            n = todo.pop()
            if n is b:
                return True
            if n in seen:
                continue
            seen.add(n)
            todo += [t.op for o in n.outs.values() for t in o.targets]
        return False

    def invalidate(self, op):
        """Mark op's outputs and everything downstream dirty, up to the outputs that pull them."""
        todo = [op]
        while todo:
            n = todo.pop()
            for o in n.outs.values():
                if not o.dirty or n is op:
                    o.dirty = True
                    todo += [t.op for t in o.targets]

    def get(self, out, ctx):
        if out.dirty:
            op = out.op
            self.log.append(op.name)
            op.updates += 1
            op.update(ctx)
            for o in op.outs.values():
                o.dirty = False
        return out.value

    def evaluate(self, op_name, ctx, out='Out'):
        """One frame: invalidate what changes by itself, then pull from the output."""
        for op in self.ops.values():
            if op.animated or any(o.mode == 'always' for o in op.outs.values()):
                self.invalidate(op)
        self.log = []
        v = self.get(self.ops[op_name].outs[out], ctx)
        self.frame += 1
        return v

    def invalidate_all(self):
        for op in self.ops.values():
            for o in op.outs.values():
                o.dirty = True


# ---- operators (our own set) ----------------------------------------------------------------
class Time(Op):
    animated = True
    inputs = {'Speed': 1.0}

    def update(self, ctx):
        self.outs['Out'].value = ctx.time * self.pull('Speed', ctx)


class Value(Op):
    inputs = {'Float': 0.0}

    def update(self, ctx):
        self.outs['Out'].value = self.pull('Float', ctx)


class Sin(Op):
    inputs = {'Value': 0.0, 'Amplitude': 1.0, 'Offset': 0.0}

    def update(self, ctx):
        self.outs['Out'].value = np.sin(self.pull('Value', ctx)) * self.pull('Amplitude', ctx) + self.pull('Offset', ctx)


class Noise(Op):                         # expensive: value noise at the context resolution
    inputs = {'Seed': 1, 'Scale': 8}
    cost = 50

    def update(self, ctx):
        w, h = ctx.res
        sc = int(self.pull('Scale', ctx))
        rng = np.random.default_rng(int(self.pull('Seed', ctx)))
        grid = rng.random((sc + 1, sc + 1))
        y, x = np.mgrid[0:h, 0:w]
        gx, gy = x / w * sc, y / h * sc
        x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
        fx, fy = gx - x0, gy - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a, b = grid[y0, x0], grid[y0, x0 + 1]
        c, d = grid[y0 + 1, x0], grid[y0 + 1, x0 + 1]
        v = (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
        self.outs['Out'].value = np.stack([v * 0.15 + 0.05, v * 0.2 + 0.06, v * 0.35 + 0.1, np.ones_like(v)], -1)


class Ring(Op):                          # an RGBA layer: a soft ring, radius and position in 0..1
    inputs = {'X': 0.5, 'Y': 0.5, 'Radius': 0.3, 'Width': 0.02, 'Color': (1.0, 0.6, 0.2)}

    def update(self, ctx):
        w, h = ctx.res
        y, x = np.mgrid[0:h, 0:w]
        r = np.hypot((x + 0.5) / w - self.pull('X', ctx), (y + 0.5) / h - self.pull('Y', ctx))
        a = np.clip(1 - np.abs(r - self.pull('Radius', ctx)) / self.pull('Width', ctx), 0, 1)
        col = np.array(self.pull('Color', ctx), float)
        self.outs['Out'].value = np.concatenate([np.broadcast_to(col, (h, w, 3)), a[..., None]], -1)


class Dot(Ring):
    inputs = {'X': 0.5, 'Y': 0.5, 'Radius': 0.0, 'Width': 0.04, 'Color': (0.3, 0.9, 0.8)}


class Blend(Op):                         # multi-input: layers composited in connection order
    inputs = {'Layers': []}

    def update(self, ctx):
        layers = self.pull('Layers', ctx)
        out = layers[0].copy()
        for L in layers[1:]:
            a = L[..., 3:4]
            out[..., :3] = out[..., :3] * (1 - a) + L[..., :3] * a
        self.outs['Out'].value = out


class RenderTarget(Op):                  # pulls its input at its own resolution, then scales to the context
    inputs = {'Input': None, 'Resolution': (60, 60)}

    def update(self, ctx):
        res = self.ins['Resolution'].const
        img = self.pull('Input', ctx.with_res(tuple(res)))
        h, w = ctx.res[1], ctx.res[0]
        yi = (np.arange(h) * img.shape[0] // h)
        xi = (np.arange(w) * img.shape[1] // w)
        self.outs['Out'].value = img[yi][:, xi]


class SumOp(Op):
    inputs = {'A': 0.0, 'B': 0.0}

    def update(self, ctx):
        self.outs['Out'].value = self.pull('A', ctx) + self.pull('B', ctx)


class Collect(Op):                       # multi-input of plain values
    inputs = {'Values': []}

    def update(self, ctx):
        self.outs['Out'].value = sum(self.pull('Values', ctx))


class Count(Op):                         # test helper: counts updates, passes the value through
    inputs = {'Value': 0.0}

    def update(self, ctx):
        self.outs['Out'].value = self.pull('Value', ctx)


def demo():
    g = Graph()
    g.add(Time, 'time', Speed=1.0)
    g.add(Noise, 'noise', Seed=7, Scale=6)
    g.add(RenderTarget, 'lowres', Resolution=(60, 60))
    g.add(Sin, 'radius', Amplitude=0.08, Offset=0.28)
    g.add(Ring, 'ring', Width=0.025)
    g.add(Sin, 'dx', Amplitude=0.3, Offset=0.5)
    g.add(Time, 'phase', Speed=1.0)
    g.add(Sin, 'dy', Amplitude=0.3, Offset=0.5)
    g.add(Value, 'quarter', Float=np.pi / 2)
    g.add(Dot, 'dot')
    g.add(Blend, 'out')
    g.connect('noise', 'Out', 'lowres', 'Input')
    g.connect('time', 'Out', 'radius', 'Value')
    g.connect('radius', 'Out', 'ring', 'Radius')
    g.connect('time', 'Out', 'dx', 'Value')
    g.add(SumOp, 'shifted')
    g.connect('phase', 'Out', 'shifted', 'A')
    g.connect('quarter', 'Out', 'shifted', 'B')
    g.connect('shifted', 'Out', 'dy', 'Value')
    g.connect('dx', 'Out', 'dot', 'X')
    g.connect('dy', 'Out', 'dot', 'Y')
    for layer in ('lowres', 'ring', 'dot'):
        g.connect(layer, 'Out', 'out', 'Layers')
    return g


def frames(g, times=(0.0, 1.0, 2.0, 3.0), res=(240, 240)):
    return [g.evaluate('out', Context(t, res)) for t in times]


def to_png(imgs, path):
    from PIL import Image
    strip = np.concatenate(imgs, 1)[..., :3]
    Image.fromarray((np.clip(strip, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)


# ---- self-test -------------------------------------------------------------------------------
def selftest():
    res = []

    def ok(name, cond, info=''):
        res.append((bool(cond), name, info))

    # 1 pull order: a multi-input pulls all children of its first input, then the next
    g = Graph()
    for n in ('a1', 'a2', 'b1'):
        g.add(Count, n)
    g.add(SumOp, 's1'); g.add(SumOp, 's2')
    g.connect('a1', 'Out', 's1', 'A'); g.connect('a2', 'Out', 's1', 'B'); g.connect('b1', 'Out', 's2', 'A')
    g.add(Collect, 'mi')
    g.connect('s1', 'Out', 'mi', 'Values'); g.connect('s2', 'Out', 'mi', 'Values')
    g.evaluate('mi', Context())
    ok('pull runs depth first: all of the first input, then the next', g.log == ['mi', 's1', 'a1', 'a2', 's2', 'b1'], ' > '.join(g.log))

    # 2 caching: a static expensive op runs once over 10 frames; the animated part runs every frame
    g = demo()
    for k in range(10):
        g.evaluate('out', Context(k / 10))
    ups = {n: g.ops[n].updates for n in ('noise', 'lowres', 'quarter', 'time', 'ring', 'dot', 'out')}
    ok('clean outputs are reused: Noise, its RenderTarget and a constant ran once in 10 frames',
       ups['noise'] == 1 and ups['lowres'] == 1 and ups['quarter'] == 1 and ups['time'] == 10 and ups['ring'] == 10 and ups['out'] == 10,
       str(ups))

    # 3 only what an edit reaches recomputes; ops nobody pulls never run
    g.add(Noise, 'orphan')
    before = {n: g.ops[n].updates for n in g.ops}
    g.ops['ring'].set('Width', 0.05)
    g.ops['time'].animated = g.ops['phase'].animated = False      # freeze time for this check
    g.evaluate('out', Context(0.95))
    ran = sorted(n for n in g.ops if g.ops[n].updates != before[n])
    ok('a parameter edit recomputes only its downstream; an unconnected op never runs',
       ran == ['out', 'ring'] and g.ops['orphan'].updates == 0, f'ran: {ran}')

    # 4 update mode override: 'always' recomputes a static op every frame
    g.ops['quarter'].outs['Out'].mode = 'always'
    q0 = g.ops['quarter'].updates
    for k in range(3):
        g.evaluate('out', Context(0.95))
    ok("an output set to update 'always' runs every frame although nothing changed",
       g.ops['quarter'].updates - q0 == 3 and g.ops['noise'].updates == 1, f"quarter +{g.ops['quarter'].updates - q0}, noise {g.ops['noise'].updates}")

    # 5 a shared op feeding two consumers runs once per frame
    g = demo()
    g.evaluate('out', Context(0.3))
    ok('one Time op feeding two Sines runs once per frame', g.log.count('time') == 1 and g.ops['time'].updates == 1, f"log has time x{g.log.count('time')}")

    # 6 loops are refused (the graph is a DAG)
    g = Graph(); g.add(SumOp, 'x'); g.add(SumOp, 'y'); g.connect('x', 'Out', 'y', 'A')
    try:
        g.connect('y', 'Out', 'x', 'A'); msg = ''
    except CycleError as e:
        msg = str(e)
    ok('a connection that closes a loop is refused', 'loop' in msg, msg)

    # 7 cache correctness: cached frames equal frames computed with every cache cleared
    g1, g2 = demo(), demo()
    cached = frames(g1)
    fresh = []
    for t in (0.0, 1.0, 2.0, 3.0):
        g2.invalidate_all()
        fresh.append(g2.evaluate('out', Context(t)))
    ok('cached evaluation gives the same pixels as evaluating everything each frame',
       all(np.array_equal(a, b) for a, b in zip(cached, fresh)) and g1.ops['noise'].updates == 1 and g2.ops['noise'].updates == 4,
       f"noise runs: cached {g1.ops['noise'].updates}, uncached {g2.ops['noise'].updates}")

    # 8 the context flows down: RenderTarget pulls its child at 60x60 and scales to the frame size
    g = demo(); img = g.evaluate('out', Context(0.0))
    low = g.ops['noise'].outs['Out'].value
    blocks = img.shape[:2] == (240, 240) and low.shape[:2] == (60, 60)
    bg = g.ops['lowres'].outs['Out'].value
    ok('RenderTarget pulls Noise at 60x60 and the 240x240 layer is 4x4 blocks of it',
       blocks and np.array_equal(bg[::4, ::4], low) and np.array_equal(bg[1::4, 2::4], low), f'noise {low.shape[1]}x{low.shape[0]}')

    # 9 pixels: at t=0 the ring radius is 0.28 and the dot sits at x sin(0)=0.5, y sin(pi/2)=0.8
    w = 240
    on_ring = img[120, int(120 + 0.28 * w)]
    dot = img[int(0.8 * w), 120]
    centre = img[120, 120]
    ok('ring at radius 0.28, dot at x 0.5 y 0.8, centre is background',
       on_ring[0] > 0.9 and dot[1] > 0.8 and centre[0] < 0.25, f'ring {on_ring[:3].round(2)}, dot {dot[:3].round(2)}, centre {centre[:3].round(2)}')
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()
    bad = 0
    if a.selftest:
        for good, name, info in selftest():
            print(f"{'PASS' if good else 'FAIL'} {name}" + (f' ({info})' if info else ''))
            bad += not good
        print('all checks passed' if not bad else f'{bad} check(s) failed')
    if a.out:
        to_png(frames(demo()), a.out)
        print('wrote', a.out)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
