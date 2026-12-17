#!/usr/bin/env python3
"""A small NodeBox 3 style node network: implicit iteration and list matching, headless.

NodeBox 3 (nodebox.net) is a node-based app for generative design and data visualisation. Its core idea,
from its "How NodeBox Works" and "Geometry" pages:

- Every port carries a list. When a node gets a list on a port that takes one value, NodeBox runs the node
  once per element and returns a list of results (implicit iteration; no for loop).
- With several connected lists the node runs as many times as the longest list, and shorter lists wrap
  around (list matching): 5 shapes and 3 colours give red, green, blue, red, green.
- Only the rendered node and what it needs are evaluated.
- Geometry is made of paths, each path of contours, each contour of points; a path has fill, stroke and
  stroke width. Wiggle has a scope: points move one by one, contours move as a whole, paths move as a whole.

This file is my own engine on that model (no NodeBox code), plus a node library (grid, ellipse, rect,
colorize, translate, rotate, scale, wiggle, connect, range, sample, random_numbers, count, slice, shuffle,
combine, hsb_color, distance), a JSON network format, an SVG/PNG renderer and a self-test.

Choices of mine where the pages I read say nothing: ports have a range, 'value' (iterated, list matched) or
'list' (the node gets the whole list once, like count/slice/shuffle); results from each iteration are
concatenated one level; an empty list on a value port runs the node 0 times; random nodes take a seed and
the same seed gives the same output.

Usage:
  python3 nbnet.py poster.json --out poster.png [--svg poster.svg]
  python3 nbnet.py poster.json --selftest
"""
import argparse, colorsys, json, math, random, sys
from dataclasses import dataclass, field

from PIL import Image, ImageDraw


# --- geometry ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass
class Path:
    contours: list                       # list of (list[Point], closed: bool)
    fill: tuple = (0, 0, 0)
    stroke: tuple = None
    stroke_width: float = 0.0

    def map_points(self, f):
        return Path([([f(p) for p in pts], c) for pts, c in self.contours], self.fill, self.stroke, self.stroke_width)

    def points(self):
        return [p for pts, _ in self.contours for p in pts]


def as_point(v):
    return v if isinstance(v, Point) else Point(float(v), float(v))


def ellipse_contour(cx, cy, w, h, n=48):
    return [Point(cx + w / 2 * math.cos(2 * math.pi * k / n), cy + h / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]


def centroid(pts):
    return Point(sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts))


# --- node library: (function, {port: (range, default)}) ---------------------------------------------------
def n_grid(columns, rows, width, height, position):
    pos = as_point(position); columns, rows = int(columns), int(rows)
    dx = width / (columns - 1) if columns > 1 else 0; dy = height / (rows - 1) if rows > 1 else 0
    return [Point(pos.x - width / 2 + c * dx, pos.y - height / 2 + r * dy) for r in range(rows) for c in range(columns)]


def n_ellipse(position, width, height):
    p = as_point(position); return Path([(ellipse_contour(p.x, p.y, width, height), True)])


def n_rect(position, width, height):
    p = as_point(position); w, h = width / 2, height / 2
    return Path([([Point(p.x - w, p.y - h), Point(p.x + w, p.y - h), Point(p.x + w, p.y + h), Point(p.x - w, p.y + h)], True)])


def n_colorize(shape, fill, stroke, stroke_width):
    return Path(shape.contours, fill, stroke, stroke_width)


def n_translate(shape, translate):
    t = as_point(translate); return shape.map_points(lambda p: Point(p.x + t.x, p.y + t.y))


def n_rotate(shape, angle, origin):
    o = as_point(origin); a = math.radians(angle); c, s = math.cos(a), math.sin(a)
    return shape.map_points(lambda p: Point(o.x + (p.x - o.x) * c - (p.y - o.y) * s, o.y + (p.x - o.x) * s + (p.y - o.y) * c))


def n_scale(shape, scale, origin):
    o = as_point(origin); f = scale / 100.0
    return shape.map_points(lambda p: Point(o.x + (p.x - o.x) * f, o.y + (p.y - o.y) * f))


def n_wiggle(shape, scope, offset, seed):
    # one random generator per call, seeded from the seed port and the shape's first point, so the same
    # network gives the same picture and different shapes get different offsets
    first = shape.points()[0] if shape.points() else Point(0, 0)
    rng = random.Random(f'{seed}:{first.x:.6f}:{first.y:.6f}')
    jit = lambda: Point(rng.uniform(-offset, offset), rng.uniform(-offset, offset))
    if scope == 'points':
        out = []
        for pts, c in shape.contours:
            out.append(([Point(p.x + d.x, p.y + d.y) for p in pts for d in [jit()]], c))
        return Path(out, shape.fill, shape.stroke, shape.stroke_width)
    if scope == 'contours':
        out = []
        for pts, c in shape.contours:
            d = jit(); out.append(([Point(p.x + d.x, p.y + d.y) for p in pts], c))
        return Path(out, shape.fill, shape.stroke, shape.stroke_width)
    d = jit(); return shape.map_points(lambda p: Point(p.x + d.x, p.y + d.y))


def n_connect(points, closed, stroke, stroke_width):
    return Path([(list(points), bool(closed))], None, stroke, stroke_width)


def n_range(start, end, step):
    out, v = [], float(start)
    while (step > 0 and v < end - 1e-12) or (step < 0 and v > end + 1e-12):
        out.append(v); v += step
    return out


def n_sample(amount, start, end):
    amount = int(amount)
    return [start + (end - start) * k / (amount - 1) for k in range(amount)] if amount > 1 else [start] * amount


def n_random_numbers(amount, start, end, seed):
    rng = random.Random(int(seed)); return [rng.uniform(start, end) for _ in range(int(amount))]


def n_count(list):
    return len(list)


def n_slice(list, start, size):
    return list[int(start):int(start) + int(size)]


def n_shuffle(list, seed):
    out = [*list]; random.Random(int(seed)).shuffle(out); return out


def n_combine(list1, list2, list3):
    return [*list1, *list2, *list3]


def n_hsb_color(hue, saturation, brightness):
    r, g, b = colorsys.hsv_to_rgb((hue % 360) / 360.0, saturation, brightness)
    return (round(r * 255), round(g * 255), round(b * 255))


def n_distance(point1, point2):
    a, b = as_point(point1), as_point(point2); return math.hypot(a.x - b.x, a.y - b.y)


def n_wave(value, period, low, high):
    return low + (high - low) * (0.5 + 0.5 * math.cos(2 * math.pi * value / period))


V, L = 'value', 'list'
NODES = {
    'grid': (n_grid, {'columns': (V, 10), 'rows': (V, 10), 'width': (V, 300), 'height': (V, 300), 'position': (V, Point(0, 0))}),
    'ellipse': (n_ellipse, {'position': (V, Point(0, 0)), 'width': (V, 100), 'height': (V, 100)}),
    'rect': (n_rect, {'position': (V, Point(0, 0)), 'width': (V, 100), 'height': (V, 100)}),
    'colorize': (n_colorize, {'shape': (V, None), 'fill': (V, (0, 0, 0)), 'stroke': (V, None), 'stroke_width': (V, 0.0)}),
    'translate': (n_translate, {'shape': (V, None), 'translate': (V, Point(0, 0))}),
    'rotate': (n_rotate, {'shape': (V, None), 'angle': (V, 0.0), 'origin': (V, Point(0, 0))}),
    'scale': (n_scale, {'shape': (V, None), 'scale': (V, 100.0), 'origin': (V, Point(0, 0))}),
    'wiggle': (n_wiggle, {'shape': (V, None), 'scope': (V, 'points'), 'offset': (V, 10.0), 'seed': (V, 0)}),
    'connect': (n_connect, {'points': (L, []), 'closed': (V, False), 'stroke': (V, (0, 0, 0)), 'stroke_width': (V, 1.0)}),
    'range': (n_range, {'start': (V, 0.0), 'end': (V, 10.0), 'step': (V, 1.0)}),
    'sample': (n_sample, {'amount': (V, 10), 'start': (V, 0.0), 'end': (V, 100.0)}),
    'random_numbers': (n_random_numbers, {'amount': (V, 10), 'start': (V, 0.0), 'end': (V, 100.0), 'seed': (V, 0)}),
    'count': (n_count, {'list': (L, [])}),
    'slice': (n_slice, {'list': (L, []), 'start': (V, 0), 'size': (V, 10)}),
    'shuffle': (n_shuffle, {'list': (L, []), 'seed': (V, 0)}),
    'combine': (n_combine, {'list1': (L, []), 'list2': (L, []), 'list3': (L, [])}),
    'hsb_color': (n_hsb_color, {'hue': (V, 0.0), 'saturation': (V, 1.0), 'brightness': (V, 1.0)}),
    'distance': (n_distance, {'point1': (V, Point(0, 0)), 'point2': (V, Point(0, 0))}),
    'wave': (n_wave, {'value': (V, 0.0), 'period': (V, 100.0), 'low': (V, 0.0), 'high': (V, 1.0)}),
}


def from_json(v):
    if isinstance(v, dict) and set(v) == {'x', 'y'}: return Point(v['x'], v['y'])
    if isinstance(v, list) and len(v) == 3 and all(isinstance(c, int) for c in v): return tuple(v)
    return v


# --- network --------------------------------------------------------------------------------------------
class Network:
    def __init__(self, spec):
        self.nodes = {n['name']: n for n in spec['nodes']}
        self.conns = {(c['input'], c['port']): c['output'] for c in spec['connections']}
        self.rendered = spec.get('rendered')
        self.calls = {}      # node name -> how many times its function ran in the last evaluate()
        for n in spec['nodes']:
            if n['type'] not in NODES: raise ValueError(f"unknown node type {n['type']}")
            for p in n.get('values', {}):
                if p not in NODES[n['type']][1]: raise ValueError(f"{n['name']}: no port {p}")
        for (inp, port), out in self.conns.items():
            if inp not in self.nodes or out not in self.nodes: raise ValueError(f'bad connection {out} -> {inp}.{port}')
        self._check_cycles()

    def _check_cycles(self):
        state = {}

        def visit(n):
            if state.get(n) == 1: raise ValueError(f'cycle through {n}')
            if state.get(n) == 2: return
            state[n] = 1
            for (inp, _), out in self.conns.items():
                if inp == n: visit(out)
            state[n] = 2
        for n in self.nodes: visit(n)

    def evaluate(self, name=None):
        name = name or self.rendered
        self.calls, cache = {}, {}

        def pull(n):
            if n in cache: return cache[n]
            node = self.nodes[n]; fn, ports = NODES[node['type']]
            args = {}
            for p, (rng, default) in ports.items():
                if (n, p) in self.conns:
                    v = pull(self.conns[(n, p)])            # every output is a list
                else:
                    v = from_json(node.get('values', {}).get(p, default))
                    v = [v] if rng == V else (v if isinstance(v, list) else [v])
                args[p] = (rng, v)
            # list matching: value ports iterate together, as many times as the longest list, shorter wrap
            value_ports = {p: v for p, (rng, v) in args.items() if rng == V}
            fixed = {p: v for p, (rng, v) in args.items() if rng == L}
            n_iter = max((len(v) for v in value_ports.values()), default=1)
            if any(len(v) == 0 for v in value_ports.values()): n_iter = 0
            out = []
            for i in range(n_iter):
                kw = {p: v[i % len(v)] for p, v in value_ports.items()}; kw.update(fixed)
                self.calls[n] = self.calls.get(n, 0) + 1
                r = fn(**kw)
                out.extend(r if isinstance(r, list) else [r])
            cache[n] = out
            return out
        return pull(name)


# --- rendering ------------------------------------------------------------------------------------------
def to_svg(shapes, size=800, bg=(250, 248, 242)):
    h = size / 2
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="{-h} {-h} {size} {size}">',
           f'<rect x="{-h}" y="{-h}" width="{size}" height="{size}" fill="rgb{bg}"/>']
    for s in shapes:
        if not isinstance(s, Path): continue
        d = ' '.join('M' + ' L'.join(f'{p.x:.2f},{p.y:.2f}' for p in pts) + (' Z' if c else '') for pts, c in s.contours if pts)
        fill = f'rgb{tuple(s.fill)}' if s.fill is not None else 'none'
        stroke = f' stroke="rgb{tuple(s.stroke)}" stroke-width="{s.stroke_width}"' if s.stroke is not None else ''
        out.append(f'<path d="{d}" fill="{fill}"{stroke}/>')
    out.append('</svg>')
    return '\n'.join(out)


def to_png(shapes, size=800, bg=(250, 248, 242), ss=2):
    img = Image.new('RGB', (size * ss, size * ss), bg); d = ImageDraw.Draw(img)
    T = lambda p: ((p.x + size / 2) * ss, (p.y + size / 2) * ss)
    for s in shapes:
        if not isinstance(s, Path): continue
        for pts, closed in s.contours:
            xy = [T(p) for p in pts]
            if len(xy) < 2: continue
            if closed and s.fill is not None: d.polygon(xy, fill=tuple(s.fill))
            if s.stroke is not None and s.stroke_width > 0:
                d.line(xy + ([xy[0]] if closed else []), fill=tuple(s.stroke), width=max(1, round(s.stroke_width * ss)))
    return img.resize((size, size), Image.LANCZOS)


# --- self-test ------------------------------------------------------------------------------------------
def selftest(poster_path):
    fails = []

    def check(ok, msg):
        print(('OK   ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)

    def net(nodes, conns, rendered):
        return Network({'nodes': nodes, 'connections': [{'output': o, 'input': i, 'port': p} for o, i, p in conns],
                        'rendered': rendered})

    # 1. implicit iteration: 3x3 and 10x10 grids drive ellipse 9 and 100 times
    for k in (3, 10):
        nw = net([{'name': 'g', 'type': 'grid', 'values': {'columns': k, 'rows': k}},
                  {'name': 'e', 'type': 'ellipse', 'values': {'width': 10, 'height': 10}}], [('g', 'e', 'position')], 'e')
        out = nw.evaluate()
        check(nw.calls == {'g': 1, 'e': k * k} and len(out) == k * k and all(isinstance(s, Path) for s in out),
              f'{k}x{k} grid -> ellipse runs {nw.calls["e"]} times, {len(out)} paths')

    # 2. list matching, the docs' example: 5 shapes, 3 colours -> red green blue red green
    R, G, B = (255, 0, 0), (0, 255, 0), (0, 0, 255)
    nw = net([{'name': 'x', 'type': 'sample', 'values': {'amount': 5, 'start': -200, 'end': 200}},
              {'name': 'r', 'type': 'rect', 'values': {'width': 20, 'height': 20}},
              {'name': 'pos', 'type': 'grid', 'values': {'columns': 5, 'rows': 1, 'width': 400, 'height': 0}},
              {'name': 'h', 'type': 'hsb_color'}, {'name': 'hs', 'type': 'sample', 'values': {'amount': 3, 'start': 0, 'end': 240}},
              {'name': 'c', 'type': 'colorize'}],
             [('pos', 'r', 'position'), ('hs', 'h', 'hue'), ('r', 'c', 'shape'), ('h', 'c', 'fill')], 'c')
    out = nw.evaluate()
    check([s.fill for s in out] == [R, G, B, R, G] and nw.calls['c'] == 5 and nw.calls['h'] == 3,
          f'5 shapes x 3 colours -> {[{R: "red", G: "green", B: "blue"}[s.fill] for s in out]} (shorter list wraps)')
    check('x' not in nw.calls, 'nodes not needed by the rendered node are not evaluated')

    # 3. ten ellipses with 10, 9, 5, 2, 1 size values: always 10 runs, sizes wrap i % n
    ok = True; seen = []
    for m in (10, 9, 5, 2, 1):
        nw = net([{'name': 'g', 'type': 'grid', 'values': {'columns': 10, 'rows': 1}},
                  {'name': 's', 'type': 'sample', 'values': {'amount': m, 'start': 10, 'end': 10 * m}},
                  {'name': 'e', 'type': 'ellipse'}], [('g', 'e', 'position'), ('s', 'e', 'width'), ('s', 'e', 'height')], 'e')
        out = nw.evaluate(); sizes = n_sample(m, 10, 10 * m)
        widths = [round(max(p.x for p in s.points()) - min(p.x for p in s.points()), 6) for s in out]
        ok &= nw.calls['e'] == 10 and widths == [round(sizes[i % m], 6) for i in range(10)]
        seen.append(len(set(widths)))
    check(ok, f'10 ellipses with 10/9/5/2/1 sizes: always 10 runs, sizes wrap (distinct sizes {seen})')

    # 4. list ports take the whole list once
    nw = net([{'name': 'g', 'type': 'grid', 'values': {'columns': 10, 'rows': 10}},
              {'name': 'e', 'type': 'ellipse'}, {'name': 'n', 'type': 'count'},
              {'name': 'sl', 'type': 'slice', 'values': {'start': 10, 'size': 5}}],
             [('g', 'e', 'position'), ('e', 'n', 'list'), ('g', 'sl', 'list')], 'n')
    out = nw.evaluate(); calls = dict(nw.calls); sl = nw.evaluate('sl')
    check(out == [100] and calls == {'g': 1, 'e': 100, 'n': 1},
          f'count gets the 100-path list once and returns {out} (calls {calls})')
    check(len(sl) == 5 and sl[0] == n_grid(10, 10, 300, 300, Point(0, 0))[10], 'slice(list, 10, 5) takes the second row start')

    # 5. one upstream node feeding two ports runs once per evaluation (cache)
    nw = net([{'name': 'g', 'type': 'grid', 'values': {'columns': 4, 'rows': 4}},
              {'name': 'd', 'type': 'distance'}, {'name': 'e', 'type': 'ellipse'}],
             [('g', 'e', 'position'), ('g', 'd', 'point1'), ('d', 'e', 'width'), ('d', 'e', 'height')], 'e')
    out = nw.evaluate()
    check(nw.calls == {'g': 1, 'd': 16, 'e': 16}, f'shared upstream runs once: calls {nw.calls}')

    # 6. empty list on a value port runs the node 0 times
    nw = net([{'name': 's', 'type': 'sample', 'values': {'amount': 0}}, {'name': 'e', 'type': 'ellipse'}],
             [('s', 'e', 'width')], 'e')
    check(nw.evaluate() == [] and 'e' not in nw.calls, 'empty list on a value port: 0 runs, empty output')

    # 7. wiggle scopes: points move alone, contours keep their shape, paths keep all distances
    two = Path([(ellipse_contour(0, 0, 100, 100, 12), True), (ellipse_contour(0, 0, 50, 50, 12), True)])
    dist = lambda pts: [math.hypot(a.x - b.x, a.y - b.y) for a in pts for b in pts]
    res = {sc: n_wiggle(two, sc, 20, 7) for sc in ('points', 'contours', 'paths')}
    same_c = lambda a, b: all(max(abs(x - y) for x, y in zip(dist(pa), dist(pb))) < 1e-9
                               for (pa, _), (pb, _) in zip(a.contours, b.contours))
    same_p = lambda a, b: max(abs(x - y) for x, y in zip(dist(a.points()), dist(b.points()))) < 1e-9
    check(not same_c(res['points'], two) and same_c(res['contours'], two) and not same_p(res['contours'], two)
          and same_p(res['paths'], two) and two.points() != res['paths'].points(),
          'wiggle scope: points distort contours; contours keep each contour but move them apart; paths move rigidly')
    check(n_wiggle(two, 'points', 20, 7).points() == res['points'].points()
          and n_wiggle(two, 'points', 20, 8).points() != res['points'].points(),
          'same seed gives the same wiggle, another seed another')

    # 8. errors are reported, not guessed
    errs = []
    for bad in ({'nodes': [{'name': 'a', 'type': 'nope'}], 'connections': []},
                {'nodes': [{'name': 'a', 'type': 'ellipse', 'values': {'radius': 3}}], 'connections': []},
                {'nodes': [{'name': 'a', 'type': 'translate'}, {'name': 'b', 'type': 'translate'}],
                 'connections': [{'output': 'a', 'input': 'b', 'port': 'shape'}, {'output': 'b', 'input': 'a', 'port': 'shape'}]}):
        try: Network(bad); errs.append('accepted')
        except ValueError as e: errs.append(str(e))
    check(all(e != 'accepted' for e in errs), f'refused: {errs}')

    # 9. the poster network
    spec = json.load(open(poster_path)); nw = Network(spec); shapes = nw.evaluate()
    paths = [s for s in shapes if isinstance(s, Path)]
    n_cells = spec_value(spec, 'grid', 'columns') * spec_value(spec, 'grid', 'rows')
    check(len(paths) == n_cells + 1 and nw.calls['dots'] == n_cells and nw.calls.get('hue', 0) == spec_value(spec, 'hues', 'amount'),
          f'poster: {len(paths)} paths ({n_cells} cells + 1 line), ellipse ran {nw.calls["dots"]} times, '
          f'{nw.calls.get("hue", 0)} colours cycled over {n_cells} cells')
    svg = to_svg(shapes)
    check(svg.count('<path ') == len(paths), f'SVG has one <path> per path ({svg.count("<path ")})')
    a = to_png(shapes).tobytes(); b = to_png(Network(spec).evaluate()).tobytes()
    check(a == b, 'poster renders the same twice')
    if fails:
        print(f'{len(fails)} check(s) failed'); sys.exit(1)
    print('nbnet: all checks passed')


def spec_value(spec, name, port):
    return next(n for n in spec['nodes'] if n['name'] == name)['values'][port]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('network')
    ap.add_argument('--out'); ap.add_argument('--svg'); ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        selftest(a.network)
    if a.out or a.svg or not a.selftest:
        nw = Network(json.load(open(a.network))); shapes = nw.evaluate()
        if a.out: to_png(shapes).save(a.out); print('wrote', a.out)
        if a.svg: open(a.svg, 'w').write(to_svg(shapes)); print('wrote', a.svg)
        print('calls:', nw.calls)
