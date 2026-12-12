#!/usr/bin/env python3
"""plotsvg -- tiny, dependency-light (pure Python + numpy) toolkit for pen-plotter / laser SVGs.

* geometry is a list of polylines, each an (N, 2) array in millimetres, grouped in numbered layers
  (one layer = one pen); output SVG uses mm units and Inkscape layers, which AxiDraw/NextDraw and
  vpype understand: <g inkscape:groupmode="layer" inkscape:label="1 black">.
* optimisation: dedupe/simplify, merge touching lines, greedy nearest-neighbour ordering with
  path reversal, re-looping of closed paths; reports draw / pen-up length before and after.
* helpers: circles, polygon hatching (even-odd, holes ok), tone hatching from a scalar field,
  clipping to a rectangle or any inside() predicate, Perlin noise.

Library use:
    import sys; sys.path.insert(0, "<skill>/scripts"); import plotsvg as ps
    d = ps.Drawing("a4")                     # or Drawing(210, 297) / Drawing("a3", landscape=True)
    d.layer(1, "black", "#111111", 0.3)
    d.add(ps.circle(105, 148, 50), layer=1)
    print(d.save("out.svg"))                 # optimises by default, returns stats dict
CLI:
    python3 plotsvg.py stats in.svg                # draw / pen-up length, path count
    python3 plotsvg.py optimize in.svg out.svg     # merge + sort + reloop an SVG made of straight segments
"""
from __future__ import annotations

import math
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

PAGE_SIZES = {  # portrait, millimetres
    "a6": (105, 148), "a5": (148, 210), "a4": (210, 297), "a3": (297, 420), "a2": (420, 594),
    "a1": (594, 841), "letter": (215.9, 279.4), "legal": (215.9, 355.6), "tabloid": (279.4, 431.8),
    "9x12in": (228.6, 304.8), "11x17in": (279.4, 431.8),
}


# --------------------------------------------------------------------------------------------- geometry
def as_poly(p) -> np.ndarray:
    return np.asarray(p, float).reshape(-1, 2)


def length(p) -> float:
    p = as_poly(p)
    return float(np.hypot(*np.diff(p, axis=0).T).sum()) if len(p) > 1 else 0.0


def is_closed(p, tol=1e-3) -> bool:
    p = as_poly(p)
    return len(p) > 2 and float(np.hypot(*(p[0] - p[-1]))) <= tol


def circle(cx, cy, r, segments=None, start=0.0):
    """Closed polyline. Default segment count keeps chord error < 0.02 mm."""
    if segments is None:
        segments = max(12, int(math.ceil(math.pi / math.acos(max(-1, 1 - 0.02 / max(r, 1e-6))))))
    t = start + np.linspace(0, 2 * np.pi, segments + 1)
    return np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)


def arc(cx, cy, r, a0, a1, segments=None):
    """Open arc from angle a0 to a1 (radians)."""
    if segments is None:
        segments = max(4, int(abs(a1 - a0) / (2 * math.pi) * len(circle(0, 0, r))))
    t = np.linspace(a0, a1, segments + 1)
    return np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)


def rect(x, y, w, h):
    return np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], float)


def rotate(p, angle, cx=0.0, cy=0.0):
    c, s = math.cos(angle), math.sin(angle)
    q = as_poly(p) - (cx, cy)
    return np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1]], 1) + (cx, cy)


def hatch_polygon(rings, spacing, angle=0.0, offset=0.0):
    """Parallel hatch lines inside polygon `rings` (list of closed rings; even-odd rule, so inner rings
    are holes). Returns 2-point segments."""
    rings = [rotate(r, -angle) for r in ([rings] if isinstance(rings, np.ndarray) and rings.ndim == 2 else rings)]
    edges = np.concatenate([np.stack([r[:-1], r[1:]], 1) for r in rings])      # (E, 2, 2)
    y0, y1 = edges[:, :, 1].min(), edges[:, :, 1].max()
    out = []
    for y in np.arange(math.floor((y0 - offset) / spacing) * spacing + offset, y1, spacing):
        a, b = edges[:, 0], edges[:, 1]
        cross = (a[:, 1] <= y) != (b[:, 1] <= y)                                # half-open rule: no double hits
        if not cross.any():
            continue
        t = (y - a[cross, 1]) / (b[cross, 1] - a[cross, 1])
        xs = np.sort(a[cross, 0] + t * (b[cross, 0] - a[cross, 0]))
        for x0, x1 in zip(xs[0::2], xs[1::2]):
            if x1 - x0 > 1e-6:
                out.append(rotate([[x0, y], [x1, y]], angle))
    return out


def hatch_field(inside, bbox, spacing, angle=0.0, step=0.5, min_len=0.5, offset=0.0):
    """Hatch lines restricted to where inside(x, y) is True (vectorised predicate on arrays).
    Use for tone: inside = lambda x, y: tone(x, y) < level. Returns polylines (2-point segments)."""
    x0, y0, x1, y1 = bbox
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2
    c, s = math.cos(angle), math.sin(angle)
    ts = np.arange(-R, R + step, step)
    out = []
    for k in np.arange(-R + offset % spacing, R, spacing):
        px = cx + ts * c - k * s
        py = cy + ts * s + k * c
        ok = (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1)
        ok &= inside(px, py)
        if not ok.any():
            continue
        edges = np.diff(np.concatenate([[0], ok.astype(np.int8), [0]]))
        for a, b in zip(np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0] - 1):
            if (b - a) * step >= min_len:
                out.append(np.array([[px[a], py[a]], [px[b], py[b]]]))
    return out


def clip_polyline(p, inside, step=0.25):
    """Split a polyline into the pieces where inside(x, y) is True (resampled at `step` mm)."""
    p = as_poly(p)
    pts = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(math.ceil(math.hypot(*(b - a)) / step)))
        pts.extend(a + (b - a) * (np.arange(1, n + 1)[:, None] / n))
    P = np.array(pts)
    ok = inside(P[:, 0], P[:, 1])
    edges = np.diff(np.concatenate([[0], ok.astype(np.int8), [0]]))
    return [P[a:b] for a, b in zip(np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]) if b - a >= 2]


def clip_to_rect(polys, x0, y0, x1, y1, step=0.25):
    inside = lambda x, y: (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)  # noqa: E731
    return [q for p in polys for q in clip_polyline(p, inside, step)]


def make_perlin(seed=0):
    """Seeded 2D gradient noise on numpy arrays, output ~[-1, 1]."""
    rng = np.random.default_rng(seed)
    perm = np.concatenate([rng.permutation(256)] * 2)
    ang = rng.uniform(0, 2 * np.pi, 256)
    gx, gy = np.cos(ang), np.sin(ang)

    def noise(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        xf, yf = x - xi, y - yi
        xi, yi = xi & 255, yi & 255
        u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)

        def g(ix, iy, dx, dy):
            h = perm[perm[ix] + iy]
            return gx[h] * dx + gy[h] * dy
        a = g(xi, yi, xf, yf) + u * (g(xi + 1, yi, xf - 1, yf) - g(xi, yi, xf, yf))
        b = g(xi, yi + 1, xf, yf - 1) + u * (g(xi + 1, yi + 1, xf - 1, yf - 1) - g(xi, yi + 1, xf, yf - 1))
        return (a + v * (b - a)) * 1.4
    return noise


# ----------------------------------------------------------------------------------------- optimisation
def simplify(p, tol):
    """Ramer-Douglas-Peucker (iterative). Keeps endpoints."""
    p = as_poly(p)
    if len(p) < 3 or tol <= 0:
        return p
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    stack = [(0, len(p) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = p[i], p[j]
        ab = b - a
        L = math.hypot(*ab)
        seg = p[i + 1:j] - a
        d = np.abs(ab[0] * seg[:, 1] - ab[1] * seg[:, 0]) / L if L > 1e-12 else np.hypot(*seg.T)
        k = int(np.argmax(d))
        if d[k] > tol:
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return p[keep]


def dedupe(p, eps=1e-6):
    p = as_poly(p)
    if len(p) < 2:
        return p
    keep = np.concatenate([[True], np.hypot(*np.diff(p, axis=0).T) > eps])
    return p[keep]


def merge(polys, tol=0.05):
    """Join polylines whose endpoints are within tol (either direction), like `vpype linemerge`."""
    polys = [as_poly(p) for p in polys if len(p) >= 2]
    if not polys:
        return []
    cell = max(tol, 1e-9)
    grid: dict[tuple, set] = {}

    def key(pt):
        return (int(math.floor(pt[0] / cell)), int(math.floor(pt[1] / cell)))

    def reg(i, end, add=True):
        pt = polys[i][0] if end == 0 else polys[i][-1]
        s = grid.setdefault(key(pt), set())
        (s.add if add else s.discard)((i, end))

    alive = [True] * len(polys)
    for i in range(len(polys)):
        if not is_closed(polys[i], tol):
            reg(i, 0); reg(i, 1)

    def find(pt, exclude):
        kx, ky = key(pt)
        best, bd = None, tol
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for (j, end) in grid.get((kx + dx, ky + dy), ()):
                    if j == exclude or not alive[j]:
                        continue
                    q = polys[j][0] if end == 0 else polys[j][-1]
                    d = math.hypot(pt[0] - q[0], pt[1] - q[1])
                    if d <= bd:
                        best, bd = (j, end), d
        return best

    out = []
    for i in range(len(polys)):
        if not alive[i]:
            continue
        alive[i] = False
        if is_closed(polys[i], tol):
            out.append(polys[i]); continue
        reg(i, 0, False); reg(i, 1, False)
        cur = polys[i]
        for direction in (1, 0):                      # grow forward from the tail, then backward from the head
            while True:
                pt = cur[-1] if direction else cur[0]
                hit = find(pt, i)
                if hit is None:
                    break
                j, end = hit
                alive[j] = False
                reg(j, 0, False); reg(j, 1, False)
                q = polys[j]
                if direction:                          # append: q must start at pt
                    q = q if end == 0 else q[::-1]
                    cur = np.concatenate([cur, q[1:]])
                else:                                  # prepend: q must end at pt
                    q = q if end == 1 else q[::-1]
                    cur = np.concatenate([q[:-1], cur])
                if is_closed(cur, tol):
                    break
        out.append(cur)
    return out


def sort_paths(polys, start=(0.0, 0.0), reverse=True, reloop=True):
    """Greedy nearest-neighbour ordering (like `vpype linesort`): from the pen position, always draw the
    path whose start (or end, if reversal is allowed) is closest. Closed paths are re-looped to begin at
    their vertex nearest to the pen (like `vpype reloop`)."""
    polys = [as_poly(p) for p in polys if len(p) >= 1]
    n = len(polys)
    if n == 0:
        return []
    S = np.array([p[0] for p in polys])
    E = np.array([p[-1] for p in polys])
    closed = np.array([is_closed(p) for p in polys])
    left = np.ones(n, bool)
    pos = np.asarray(start, float)
    out = []
    for _ in range(n):
        ds = np.hypot(*(S - pos).T)
        de = np.hypot(*(E - pos).T) if reverse else np.full(n, np.inf)
        ds[~left] = np.inf
        de[~left] = np.inf
        i_s, i_e = int(np.argmin(ds)), int(np.argmin(de))
        if ds[i_s] <= de[i_e]:
            i, p = i_s, polys[i_s]
        else:
            i, p = i_e, polys[i_e][::-1]
        if reloop and closed[i]:
            k = int(np.argmin(np.hypot(*(p[:-1] - pos).T)))
            p = np.concatenate([p[k:-1], p[:k + 1]])
        left[i] = False
        out.append(p)
        pos = p[-1]
    return out


def stats(polys, start=(0.0, 0.0), return_home=False):
    """Draw length, pen-up (travel) length and pen lifts for polylines drawn in the given order."""
    pos = np.asarray(start, float)
    draw = up = 0.0
    for p in polys:
        p = as_poly(p)
        up += math.hypot(*(p[0] - pos))
        draw += length(p)
        pos = p[-1]
    if return_home and polys:
        up += math.hypot(*(pos - np.asarray(start, float)))
    return {"paths": len(polys), "draw_mm": round(draw, 1), "penup_mm": round(up, 1)}


def optimize(polys, merge_tol=0.05, simplify_tol=0.0, start=(0.0, 0.0), reverse=True):
    """dedupe -> (simplify) -> merge -> sort -> merge again (sorting often lines up new joins)."""
    ps = [dedupe(p) for p in polys]
    ps = [p for p in ps if len(p) >= 2]
    if simplify_tol > 0:
        ps = [simplify(p, simplify_tol) for p in ps]
    ps = merge(ps, merge_tol)
    ps = sort_paths(ps, start, reverse)
    return merge_sequential(ps, merge_tol)


def merge_sequential(polys, tol):
    """Concatenate consecutive paths whose gap is <= tol (keeps the order)."""
    out = []
    for p in polys:
        if out and math.hypot(*(out[-1][-1] - p[0])) <= tol:
            out[-1] = np.concatenate([out[-1], p[1:]])
        else:
            out.append(p)
    return out


# ---------------------------------------------------------------------------------------------- drawing
class Drawing:
    def __init__(self, width="a4", height=None, landscape=False):
        if isinstance(width, str):
            w, h = PAGE_SIZES[width.lower()]
        else:
            w, h = float(width), float(height)
        if landscape and h > w or not landscape and isinstance(width, str) and w > h:
            w, h = h, w
        self.width, self.height = w, h
        self.layers: dict[int, dict] = {}

    def layer(self, lid=1, name=None, color="#000000", pen_width=0.3):
        """AxiDraw plots layers in ascending number; the label must start with the number."""
        L = self.layers.setdefault(lid, {"paths": []})
        L.update(name=name or f"pen {lid}", color=color, pen_width=pen_width)
        return L

    def add(self, poly, layer=1):
        if layer not in self.layers:
            self.layer(layer)
        p = as_poly(poly)
        if len(p) >= 2:
            self.layers[layer]["paths"].append(p)

    def add_many(self, polys, layer=1):
        for p in polys:
            self.add(p, layer)

    def stats(self):
        per = {lid: stats(L["paths"]) for lid, L in sorted(self.layers.items())}
        tot = {k: round(sum(s[k] for s in per.values()), 1) for k in ("paths", "draw_mm", "penup_mm")}
        tot["paths"] = int(tot["paths"])
        return tot, per

    def optimize(self, merge_tol=0.05, simplify_tol=0.0):
        """Optimise each layer separately (a pen change separates them). Returns before/after totals."""
        before, _ = self.stats()
        for L in self.layers.values():
            L["paths"] = optimize(L["paths"], merge_tol, simplify_tol)
        after, _ = self.stats()
        saved = 100 * (1 - after["penup_mm"] / before["penup_mm"]) if before["penup_mm"] else 0.0
        return {"before": before, "after": after, "penup_saved_pct": round(saved, 1)}

    def to_svg(self, precision=3):
        f = f"{{:.{precision}f}}"
        out = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" '
               'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
               f'width="{self.width:g}mm" height="{self.height:g}mm" viewBox="0 0 {self.width:g} {self.height:g}">']
        for lid, L in sorted(self.layers.items()):
            out.append(f'<g inkscape:groupmode="layer" inkscape:label="{lid} {L["name"]}" id="layer{lid}" '
                       f'style="fill:none;stroke:{L["color"]};stroke-width:{L["pen_width"]};'
                       'stroke-linecap:round;stroke-linejoin:round">')
            for p in L["paths"]:
                d = "M" + " L".join(f"{f.format(x)},{f.format(y)}" for x, y in p)
                out.append(f'<path d="{d}"/>')
            out.append("</g>")
        out.append("</svg>")
        return "\n".join(out)

    def save(self, path, optimize=True, merge_tol=0.05, simplify_tol=0.0):
        """Write the SVG. Returns stats (with before/after when optimize=True)."""
        if optimize:
            result = self.optimize(merge_tol, simplify_tol)
        else:
            result = {"after": self.stats()[0]}
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.to_svg())
        return result

    def travel_preview_svg(self, stroke="#bbbbbb", travel="#e0301e"):
        """A *preview-only* SVG: drawn paths in grey plus pen-up moves in red. Never send it to a plotter."""
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width:g}mm" height="{self.height:g}mm" '
               f'viewBox="0 0 {self.width:g} {self.height:g}"><g fill="none" stroke-linecap="round">']
        for L in self.layers.values():
            pos = np.zeros(2)
            for p in L["paths"]:
                out.append(f'<path stroke="{travel}" stroke-width="0.25" d="M{pos[0]:.2f},{pos[1]:.2f} L{p[0][0]:.2f},{p[0][1]:.2f}"/>')
                out.append(f'<path stroke="{stroke}" stroke-width="0.3" d="M' + " L".join(f"{x:.2f},{y:.2f}" for x, y in p) + '"/>')
                pos = p[-1]
        out.append("</g></svg>")
        return "\n".join(out)


# ------------------------------------------------------------------------------------------ SVG reading
_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _parse_d(d):
    """Polylines from a path 'd' with M/L/H/V/Z (absolute or relative). Curves are not supported:
    flatten them first (e.g. `vpype read in.svg write flat.svg`)."""
    toks = re.findall(rf"[MmLlHhVvZzCcSsQqTtAa]|{_NUM}", d)
    polys, cur, pos, start, cmd, i = [], [], np.zeros(2), np.zeros(2), None, 0
    while i < len(toks):
        t = toks[i]
        if re.fullmatch(r"[A-Za-z]", t):
            cmd = t; i += 1
            if cmd in "Zz":
                if cur:
                    cur.append(start.copy()); polys.append(cur); cur = []
                pos = start.copy()
                continue
            if cmd in "CcSsQqTtAa":
                raise ValueError("curves in path data: flatten first (vpype read ... write ...)")
            continue
        if cmd in "Mm":
            p = np.array([float(toks[i]), float(toks[i + 1])]); i += 2
            pos = pos + p if cmd == "m" else p
            if cur and len(cur) > 1:
                polys.append(cur)
            cur, start = [pos.copy()], pos.copy()
            cmd = "l" if cmd == "m" else "L"               # implicit lineto after moveto
        elif cmd in "Ll":
            p = np.array([float(toks[i]), float(toks[i + 1])]); i += 2
            pos = pos + p if cmd == "l" else p
            cur.append(pos.copy())
        elif cmd in "Hh":
            v = float(toks[i]); i += 1
            pos = np.array([pos[0] + v if cmd == "h" else v, pos[1]]); cur.append(pos.copy())
        elif cmd in "Vv":
            v = float(toks[i]); i += 1
            pos = np.array([pos[0], pos[1] + v if cmd == "v" else v]); cur.append(pos.copy())
        else:
            i += 1
    if len(cur) > 1:
        polys.append(cur)
    return [np.array(p) for p in polys]


def read_svg(path):
    """Read <path>/<polyline>/<polygon>/<line> (no transforms, no curves) grouped by top-level <g>.
    Returns (width_mm, height_mm, {layer_label: [polylines]}) in viewBox user units."""
    root = ET.parse(path).getroot()
    vb = [float(v) for v in root.get("viewBox", "0 0 0 0").replace(",", " ").split()]
    layers: dict[str, list] = {}

    def walk(el, label):
        tag = el.tag.split("}")[-1]
        if tag == "g":
            lab = el.get("{http://www.inkscape.org/namespaces/inkscape}label") or el.get("id") or label
            for ch in el:
                walk(ch, lab if label == "root" else label)
            return
        if el.get("transform"):
            raise ValueError("transforms are not supported: use vpype for arbitrary SVGs")
        polys = []
        if tag == "path":
            polys = _parse_d(el.get("d", ""))
        elif tag in ("polyline", "polygon"):
            pts = np.array([float(v) for v in re.findall(_NUM, el.get("points", ""))]).reshape(-1, 2)
            polys = [np.vstack([pts, pts[:1]]) if tag == "polygon" else pts]
        elif tag == "line":
            polys = [np.array([[float(el.get(k, 0)) for k in ("x1", "y1")], [float(el.get(k, 0)) for k in ("x2", "y2")]])]
        if polys:
            layers.setdefault(label, []).extend(polys)

    for ch in root:
        walk(ch, "root")
    return vb[2], vb[3], layers


def _cli(argv):
    if len(argv) >= 2 and argv[0] == "stats":
        w, h, layers = read_svg(argv[1])
        for lab, polys in layers.items():
            print(lab, stats(polys))
        return 0
    if len(argv) >= 3 and argv[0] == "optimize":
        w, h, layers = read_svg(argv[1])
        d = Drawing(w, h)
        for k, (lab, polys) in enumerate(layers.items(), 1):
            m = re.match(r"\s*(\d+)\s*(.*)", lab)
            lid = int(m.group(1)) if m else k
            d.layer(lid, (m.group(2) if m else lab) or f"pen {lid}")
            d.add_many(polys, lid)
        print(d.save(argv[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
