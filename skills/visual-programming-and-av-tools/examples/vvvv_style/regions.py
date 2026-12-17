#!/usr/bin/env python3
"""vvvv-style spreads and loop regions in Python, written from The Gray Book's "Loops" page (vvvv gamma), the
vvvv beta spreads tutorial and two vvvv forum answers. Our own code; nothing from vvvv is used.

Rules followed:
- beta node spreading: a node fed spreads of different lengths draws as many slices as the longest and takes the
  shorter ones from the start again (5 X with 2 Y: the third point uses Y slice 0). An input that doesn't take
  spreads uses only the first slice.
- gamma ForEach: one iteration per slice of the spliced inputs, as many as the SHORTEST spread (20 and 15 give 15).
- gamma Repeat: Iteration Count iterations whatever the spreads' lengths; spliced spreads are read at
  index modulo their slice count.
- a direct (unspliced) connection gives every iteration the same whole value.
- an accumulator is read and written by each iteration and passed to the next; the output accumulator is the
  value after the last iteration. Output splicers collect one slice per iteration.
- Keep (per iteration) decides whether that iteration's result goes into the output splicers; it has no influence
  on accumulators (a vvvv dev confirmed the fix on the forum).
- Break: the breaking iteration still completes (its splicer slice and accumulator change count); the Break
  output says whether the loop was cut short.
- an immutable value changed inside a loop and not written back (through an accumulator) starts from the same
  old value every iteration.
Our own choice where the sources are silent: an empty spread makes a spreading node output an empty spread.

Usage: python3 regions.py --selftest [--out regions.png]
"""
import argparse
import math
import sys
from dataclasses import dataclass, replace


def spread_node(fn, *inputs, spreadable=None):
    """beta-style node: call fn once per slice, max slice count, shorter inputs wrap."""
    spreadable = spreadable or [True] * len(inputs)
    ins = [list(x) if isinstance(x, (list, tuple)) else [x] for x in inputs]
    ins = [x if s else x[:1] for x, s in zip(ins, spreadable)]
    if any(len(x) == 0 for x in ins):
        return []
    n = max(len(x) for x in ins)
    return [fn(*[x[i % len(x)] for x in ins]) for i in range(n)]


class Result:
    def __init__(self, splicers, accumulators, broke, iterations):
        self.splicers, self.accumulators, self.broke, self.iterations = splicers, accumulators, broke, iterations


def _loop(n, splice, direct, acc, body, wrap):
    outs, broke, done = {}, False, 0
    acc = dict(acc)
    for i in range(n):
        sl = {k: (v[i % len(v)] if wrap else v[i]) for k, v in splice.items()}
        r = body(i, sl, direct, acc)           # returns dict: out splicer values, accumulators, keep, brk
        acc.update(r.get('acc', {}))           # accumulators change whatever Keep says
        if r.get('keep', True):
            for k, v in r.get('out', {}).items():
                outs.setdefault(k, []).append(v)
        done += 1
        if r.get('brk', False):
            broke = True
            break
    return Result(outs, acc, broke, done)


def foreach(splice, body, direct=None, acc=None):
    n = min((len(v) for v in splice.values()), default=0)
    return _loop(n, splice, direct or {}, acc or {}, body, wrap=False)


def repeat(count, body, splice=None, direct=None, acc=None):
    splice = splice or {}
    if any(len(v) == 0 for v in splice.values()):
        count = 0
    return _loop(count, splice, direct or {}, acc or {}, body, wrap=True)


@dataclass(frozen=True)
class Counter:                                   # an immutable record, like a VL record type
    value: int = 0

    def increase(self):
        return replace(self, value=self.value + 1)


class MutableCounter:                            # the 'mutable' (class) variant
    def __init__(self):
        self.value = 0

    def increase(self):
        self.value += 1
        return self


# ---- demo / render ---------------------------------------------------------------------------
def linear_spread(center, width, count):         # vvvv's LinearSpread: centred, slices in the middle of cells
    return [center - width / 2 + width * (i + 0.5) / count for i in range(count)]


PALETTE = [(240, 120, 60), (70, 190, 180), (240, 210, 90)]
SIZES = [10, 16, 7, 13]


def panels():
    xs = linear_spread(0.5, 0.9, 24)
    beta = spread_node(lambda x, c, s: (x, 0.5 + 0.3 * math.sin(x * 9), c, s), xs, PALETTE, SIZES)
    fe = foreach({'x': xs, 'c': PALETTE, 's': SIZES},
                 lambda i, sl, d, a: {'out': {'p': (sl['x'], 0.5 + 0.3 * math.sin(sl['x'] * 9), sl['c'], sl['s'])}})

    def step(i, sl, d, a):                       # spiral: angle and radius carried in accumulators
        ang, r = a['ang'] + d['turn'], a['r'] + 0.008
        p = (0.5 + r * math.cos(ang), 0.5 + r * math.sin(ang), sl['c'], sl['s'] * 0.6)
        return {'out': {'p': p}, 'acc': {'ang': ang, 'r': r}, 'keep': i % 4 != 3, 'brk': r > 0.42}

    rep = repeat(100, step, splice={'c': PALETTE, 's': SIZES}, direct={'turn': 0.3}, acc={'ang': 0.0, 'r': 0.0})
    return beta, fe.splicers['p'], rep


def render(path):
    from PIL import Image, ImageDraw
    S, ss = 300, 3
    beta, fe, rep = panels()
    img = Image.new('RGB', (S * 3 * ss + 2 * 4 * ss, S * ss), (14, 16, 22))
    d = ImageDraw.Draw(img)
    for k, pts in enumerate((beta, fe, rep.splicers['p'])):
        ox = k * (S + 4) * ss
        d.rectangle([ox, 0, ox + S * ss - 1, S * ss - 1], fill=(20, 22, 30))
        for x, y, c, s in pts:
            cx, cy, r = ox + x * S * ss, y * S * ss, s * ss
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    img.resize((img.width // ss, img.height // ss), Image.LANCZOS).save(path)


# ---- self-test -------------------------------------------------------------------------------
def selftest():
    res = []

    def ok(name, cond, info=''):
        res.append((bool(cond), name, info))

    X, Y = [10, 20, 30, 40, 50], [1, 2]
    pts = spread_node(lambda x, y: (x, y), X, Y)
    ok('beta spreading: 5 X with 2 Y gives 5 points and the third uses Y slice 0', len(pts) == 5 and pts[2] == (30, 1)
       and [p[1] for p in pts] == [1, 2, 1, 2, 1], str(pts))

    nonsp = spread_node(lambda x, y: x + y, X, [100, 200], spreadable=[True, False])
    ok('an input that takes no spreads uses only its first slice', nonsp == [110, 120, 130, 140, 150], str(nonsp))

    r = foreach({'a': list(range(20)), 'b': list(range(15))}, lambda i, sl, d, a: {'out': {'s': sl['a'] + sl['b']}})
    ok('ForEach over 20 and 15 slices runs 15 times', r.iterations == 15 and len(r.splicers['s']) == 15)

    r = repeat(7, lambda i, sl, d, a: {'out': {'v': sl['v']}}, splice={'v': ['a', 'b', 'c']})
    ok('Repeat 7 over 3 slices reads index modulo 3', ''.join(r.splicers['v']) == 'abcabca', ''.join(r.splicers['v']))

    r = repeat(5, lambda i, sl, d, a: {'out': {'p': (sl['x'], sl['y'])}}, splice={'x': X, 'y': Y})
    fe = foreach({'x': X, 'y': Y}, lambda i, sl, d, a: {'out': {'p': (sl['x'], sl['y'])}})
    ok('Repeat 5 over (5 X, 2 Y) equals beta spreading; ForEach over the same gives 2',
       r.splicers['p'] == pts and fe.splicers['p'] == [(10, 1), (20, 2)])

    r = foreach({'v': [3, 1, 4, 1, 5]}, lambda i, sl, d, a: {'out': {'run': a['sum'] + sl['v']}, 'acc': {'sum': a['sum'] + sl['v']}},
                acc={'sum': 0})
    ok('accumulator: running sums out of the splicer, 14 out of the accumulator',
       r.splicers['run'] == [3, 4, 8, 9, 14] and r.accumulators['sum'] == 14, str(r.splicers['run']))

    r = foreach({'v': [3, 1, 4, 1, 5]}, lambda i, sl, d, a: {'out': {'run': a['sum'] + sl['v']}, 'acc': {'sum': a['sum'] + sl['v']},
                                                         'keep': i != 0}, acc={'sum': 0})
    ok('Keep false on iteration 0 drops its slice but the accumulator still holds its 3',
       r.splicers['run'] == [4, 8, 9, 14] and r.accumulators['sum'] == 14, str(r.splicers['run']))

    body = lambda i, sl, d, a: {'out': {'v': sl['v']}, 'acc': {'n': a['n'] + 1}, 'brk': sl['v'] > 2}
    r = foreach({'v': [1, 2, 3, 4, 5]}, body, acc={'n': 0})
    r2 = foreach({'v': [1, 2]}, body, acc={'n': 0})
    ok('Break at value 3: the breaking iteration still lands (1, 2, 3; accumulator 3); Break out true, false when not hit',
       r.splicers['v'] == [1, 2, 3] and r.accumulators['n'] == 3 and r.broke and not r2.broke)

    r = repeat(3, lambda i, sl, d, a: {'out': {'n': len(d['whole'])}}, direct={'whole': X})
    ok('a direct connection hands every iteration the whole spread', r.splicers['n'] == [5, 5, 5])

    c0 = Counter()
    naive = repeat(3, lambda i, sl, d, a: {'out': {'v': d['c'].increase().value}}, direct={'c': c0})
    fixed = repeat(3, lambda i, sl, d, a: (lambda c: {'out': {'v': c.value}, 'acc': {'c': c}})(a['c'].increase()), acc={'c': c0})
    m = MutableCounter()
    mut = repeat(3, lambda i, sl, d, a: {'out': {'v': d['c'].increase().value}}, direct={'c': m})
    ok('immutable counter not written back counts 1,1,1; through an accumulator 1,2,3; the mutable one 1,2,3',
       naive.splicers['v'] == [1, 1, 1] and fixed.splicers['v'] == [1, 2, 3] and mut.splicers['v'] == [1, 2, 3]
       and c0.value == 0, f"{naive.splicers['v']} / {fixed.splicers['v']} / {mut.splicers['v']}")

    beta, fe, rep = panels()
    ok('demo: 24 circles from beta spreading, 3 from ForEach (shortest is the palette), spiral breaks before 100',
       len(beta) == 24 and len(fe) == 3 and rep.broke and rep.iterations < 100
       and len(rep.splicers['p']) == rep.iterations - rep.iterations // 4,
       f'spiral ran {rep.iterations}, kept {len(rep.splicers["p"])}')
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
        render(a.out)
        print('wrote', a.out)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
