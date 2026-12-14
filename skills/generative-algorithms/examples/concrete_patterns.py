#!/usr/bin/env python3
"""Seamless 'concrete art' SVG patterns from the command line, in the spirit of Konstrukt
(github.com/MarcelMue/konstrukt): one reusable motif tile, any output size, a few colour flags.
Our own code and designs; the CLI mirrors Konstrukt's documented flags.

  python3 concrete_patterns.py --pattern quarters --width 800 --height 500 --filename q.svg
  python3 concrete_patterns.py --pattern hexweave --randomize --seed 4 --filename h.svg --out h.png
  python3 concrete_patterns.py --selftest         # seam, seed and flag checks

How it stays seamless: every motif shape is emitted at the 9 offsets (-P..P) around the tile and
clipped by an SVG <pattern> of size P, so a shape that crosses the tile edge continues on the
other side. --naive skips the wrap (used by the self-test as a negative control).
"""
import argparse
import colorsys
import io
import math
import random
import sys

PATTERNS = {}


def pattern(name, period):
    def deco(fn):
        PATTERNS[name] = (fn, period)
        return fn
    return deco


@pattern('quarters', lambda: (120, 120))
def quarters(P, c):
    w, h = P
    s = [f'<rect width="{w}" height="{h}" fill="{c[0]}"/>']
    for x, y in ((0, 0), (w, 0), (0, h), (w, h)):           # quarter discs meet at every tile corner
        s.append(f'<circle cx="{x}" cy="{y}" r="{w * 0.42:.2f}" fill="{c[1]}"/>')
        s.append(f'<circle cx="{x}" cy="{y}" r="{w * 0.24:.2f}" fill="{c[2]}"/>')
    d = w * 0.2                                               # diamond in the middle
    s.append(f'<path d="M{w/2} {h/2-d} L{w/2+d} {h/2} L{w/2} {h/2+d} L{w/2-d} {h/2} Z" fill="{c[2]}"/>')
    s.append(f'<rect x="{w*0.62}" y="{h*0.88}" width="{w*0.76}" height="{h*0.24}" fill="{c[1]}" '
             f'opacity="0.55"/>')                            # a bar that runs across the right edge
    return s


@pattern('hexweave', lambda: (104, 180))                     # 180/104 ~ sqrt(3): near-regular hexagons
def hexweave(P, c):
    w, h = P
    r = w / math.sqrt(3) * 0.98
    s = [f'<rect width="{w}" height="{h}" fill="{c[0]}"/>']
    for cx, cy in ((0, 0), (w, 0), (w / 2, h / 2), (0, h), (w, h)):
        pts = ' '.join(f'{cx + r * math.cos(math.radians(30 + 60 * k)):.2f},'
                       f'{cy + r * math.sin(math.radians(30 + 60 * k)):.2f}' for k in range(6))
        s.append(f'<polygon points="{pts}" fill="none" stroke="{c[1]}" stroke-width="{w*0.16:.2f}"/>')
        s.append(f'<polygon points="{pts}" fill="none" stroke="{c[2]}" stroke-width="{w*0.05:.2f}"/>')
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{w*0.12:.2f}" fill="{c[2]}"/>')
    return s


@pattern('zigzag', lambda: (96, 96))
def zigzag(P, c):
    w, h = P
    s = [f'<rect width="{w}" height="{h}" fill="{c[0]}"/>']
    for k, col in enumerate((c[1], c[2], c[1])):            # chevron bands, one zig per tile
        y = h * (0.15 + 0.33 * k)
        s.append(f'<polyline points="{-w/2},{y+h*0.18} 0,{y} {w/2},{y+h*0.18} {w},{y} {w*1.5},{y+h*0.18}" '
                 f'fill="none" stroke="{col}" stroke-width="{h*0.11:.2f}" stroke-linejoin="miter"/>')
    return s


def palette(seed, randomize, flags):
    rng = random.Random(seed)
    if randomize:                                             # like Konstrukt: ignore colour flags
        h0 = rng.random()
        out = []
        for i in range(3):
            r, g, b = colorsys.hls_to_rgb((h0 + i * (0.33 + rng.random() * 0.1)) % 1,
                                          (0.2, 0.55, 0.8)[i] + rng.uniform(-0.08, 0.08), 0.45 + rng.random() * 0.4)
            out.append('#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255)))
        return out
    return [f or d for f, d in zip(flags, ('#f3ece0', '#d1495b', '#00798c'))]


def build_svg(name, width, height, colors, naive=False):
    fn, period = PATTERNS[name]
    P = period()
    pw, ph = P
    shapes = fn(P, colors)
    offsets = [(0, 0)] if naive else [(dx * pw, dy * ph) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    body = shapes[:1] + [f'<g transform="translate({dx} {dy})">{"".join(shapes[1:])}</g>' for dx, dy in offsets]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">\n<defs><pattern id="tile" width="{pw}" height="{ph}" '
            f'patternUnits="userSpaceOnUse">{"".join(body)}</pattern></defs>\n'
            f'<rect width="{width}" height="{height}" fill="url(#tile)"/>\n</svg>\n')


def rasterize(svg, out=None):
    import cairosvg
    from PIL import Image
    png = cairosvg.svg2png(bytestring=svg.encode())
    if out:
        open(out, 'wb').write(png)
    return Image.open(io.BytesIO(png)).convert('RGB')


def seam_ratio(img, period_x):
    """Colour jump across the tile edge (column P-1 -> P) relative to the typical jump between
    neighbouring columns inside the tile. Cut shapes at the edge make it spike."""
    import numpy as np
    a = np.asarray(img, dtype=float)
    cols = np.abs(np.diff(a, axis=1)).mean(axis=(0, 2))      # jump between column i and i+1
    inside = np.median(np.concatenate([cols[:period_x - 1], cols[period_x:2 * period_x - 1]]))
    return cols[period_x - 1] / max(inside, 1e-6), cols[period_x - 1]


def selftest():
    import numpy as np
    ok = True

    def check(name, cond, info=''):
        nonlocal ok
        ok &= bool(cond)
        print(f"{'ok  ' if cond else 'FAIL'} {name} {info}")
    flags = (None, None, None)
    for name, (_, period) in PATTERNS.items():
        pw, ph = period()
        col = palette(1, False, flags)
        good = rasterize(build_svg(name, 2 * pw, 2 * ph, col))
        bad = rasterize(build_svg(name, 2 * pw, 2 * ph, col, naive=True))
        rg, jg = seam_ratio(good, pw)
        rb, jb = seam_ratio(bad, pw)
        # wrapped: the jump across the tile edge is no bigger than a normal in-tile edge column;
        # naive (negative control): shapes are cut, so the edge jump is much larger
        check(f'{name}: seamless across x edge', jg <= 1.5 * np.percentile(
            np.abs(np.diff(np.asarray(good, dtype=float), axis=1)).mean(axis=(0, 2)), 95),
            f'(edge jump {jg:.1f}, ratio {rg:.1f})')
        if name == 'quarters':      # negative control: its bar is drawn once and crosses the edge
            check(f'{name}: naive tile shows a seam', jb > 2 * jg + 1, f'(edge jump {jb:.1f} vs {jg:.1f})')
        g = np.asarray(good, dtype=float)
        rows = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))
        check(f'{name}: seamless across y edge', rows[ph - 1] <= 1.5 * np.percentile(rows, 95),
              f'(edge jump {rows[ph - 1]:.1f})')
        check(f'{name}: period repeats', np.abs(g[:ph, :pw] - g[ph:, pw:]).mean() < 0.5)
        check(f'{name}: not blank', g.std() >= 3, f'(stddev {g.std():.1f})')
    a = build_svg('quarters', 300, 200, palette(7, True, flags))
    b = build_svg('quarters', 300, 200, palette(7, True, flags))
    c = build_svg('quarters', 300, 200, palette(8, True, flags))
    check('same seed gives the same SVG bytes', a == b)
    check('another seed gives other colours', a != c)
    check('--randomize ignores colour flags', palette(7, True, ('#000000',) * 3) == palette(7, True, flags))
    check('colour flags are used', palette(0, False, ('#111111', None, None))[0] == '#111111')
    wide = rasterize(build_svg('zigzag', 500, 130, palette(1, False, flags)))
    check('any output size (500x130)', wide.size == (500, 130))
    print('SELFTEST', 'PASSED' if ok else 'FAILED')
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pattern', choices=sorted(PATTERNS), default='quarters')
    ap.add_argument('--width', type=int, default=500)
    ap.add_argument('--height', type=int, default=500)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--randomize', action='store_true')
    for i in (1, 2, 3):
        ap.add_argument(f'--color{i}')
    ap.add_argument('--filename', help='SVG output')
    ap.add_argument('--out', help='PNG output (cairosvg)')
    ap.add_argument('--sheet', action='store_true', help='--out gets all patterns side by side')
    ap.add_argument('--naive', action='store_true', help='no edge wrap (shows seams)')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    cols = palette(a.seed, a.randomize, (a.color1, a.color2, a.color3))
    if a.sheet:
        from PIL import Image
        names = sorted(PATTERNS)
        sheet = Image.new('RGB', (len(names) * (a.width + 20) + 20, a.height + 40), (24, 24, 28))
        for i, n in enumerate(names):
            sheet.paste(rasterize(build_svg(n, a.width, a.height, palette(a.seed + i, a.randomize, (a.color1, a.color2, a.color3)))),
                        (20 + i * (a.width + 20), 20))
        sheet.save(a.out or 'concrete_patterns.png')
        return
    svg = build_svg(a.pattern, a.width, a.height, cols, a.naive)
    if a.filename or not a.out:
        open(a.filename or f'{a.pattern}.svg', 'w').write(svg)
    if a.out:
        rasterize(svg, a.out)


if __name__ == '__main__':
    main()
