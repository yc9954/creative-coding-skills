#!/usr/bin/env python3
"""Islamic star patterns by Hankin's "polygons in contact" method, with over-under interlacing.

Method (E. H. Hankin 1925, as made precise in C. S. Kaplan, "Islamic star patterns from polygons in
contact", Graphics Interface 2005; this code is written from that description):
  1. take an edge-to-edge tiling of the plane (4.4.4.4, 6.6.6, 4.8.8, 3.12.12 here);
  2. at the midpoint of every edge (a "contact point") draw two rays into each tile, each at the contact
     angle theta to the edge, so the two lines cross the edge as an X;
  3. inside each tile, pair the rays greedily by cost AP + PD (rays AB, CD meeting at P; a collinear
     facing pair costs AD), cheapest first, each ray used once, and cut each ray at its meeting point;
  4. erase the tiling. The lines join across tiles into long strands; draw them as straps that go
     alternately over and under at every crossing.
Varying theta smoothly across the plane gives Kaplan's "Islamic parquet deformations".

For a regular n-gon with inradius a and half-angle phi = pi/n, the rays from two neighbouring edges meet
on the line to the vertex at distance d = (a - s sin theta)/cos phi from the centre, where
s = a sin phi / cos(theta - phi) is how far the ray runs; so theta -> 0 puts the star tips on the
vertices and theta -> 90 degrees pulls them all into the centre.

  python3 islamic_star.py --out islamic_star.png
  python3 islamic_star.py --selftest      # 11 checks
"""
import argparse
import math
import sys
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

D2R = math.pi / 180


# ---------------------------------------------------------------- tilings (edge length 1)


def reg(cx, cy, n, R, a0):
    k = np.arange(n)
    ang = a0 + 2 * math.pi * k / n
    return np.stack([cx + R * np.cos(ang), cy + R * np.sin(ang)], 1)


def circ(n):
    return 1 / (2 * math.sin(math.pi / n))


def tiling(name, nx, ny):
    """Polygons (counter-clockwise vertex arrays) of a periodic patch and the lattice vectors (a1, a2)."""
    polys = []
    if name == "4.4.4.4":
        a1, a2 = np.array([1.0, 0]), np.array([0, 1.0])
        cells = [(4, circ(4), 45 * D2R, np.zeros(2))]
    elif name == "6.6.6":
        a1, a2 = np.array([math.sqrt(3), 0]), np.array([math.sqrt(3) / 2, 1.5])
        cells = [(6, 1.0, 30 * D2R, np.zeros(2))]
    elif name == "4.8.8":
        L = 1 + math.sqrt(2)
        a1, a2 = np.array([L, 0]), np.array([0, L])
        cells = [(8, circ(8), 22.5 * D2R, np.zeros(2)), (4, circ(4), 0.0, (a1 + a2) / 2)]
    elif name == "3.12.12":
        r12 = 1 / (2 * math.tan(math.pi / 12))
        a1, a2 = np.array([2 * r12, 0]), np.array([r12, math.sqrt(3) * r12])
        cells = [(12, circ(12), 15 * D2R, np.zeros(2)),
                 (3, circ(3), 30 * D2R, (a1 + a2) / 3), (3, circ(3), 90 * D2R, 2 * (a1 + a2) / 3)]
    else:
        raise ValueError(name)
    for i in range(-nx, nx + 1):
        for j in range(-ny, ny + 1):
            o = i * a1 + j * a2
            for n, R, a0, off in cells:
                c = o + off
                polys.append(reg(c[0], c[1], n, R, a0))
    return polys, a1, a2


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


def key(p, q=1e-6):
    return (round(p[0] / q), round(p[1] / q))


# ---------------------------------------------------------------- Hankin's construction


def ray_hit(o1, d1, o2, d2):
    """Forward parameters (s, t) where o1 + s d1 = o2 + t d2, or None."""
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    w = o2 - o1
    s = (w[0] * d2[1] - w[1] * d2[0]) / den
    t = (w[0] * d1[1] - w[1] * d1[0]) / den
    return s, t


def motif(poly, theta_of):
    """Segments (start, end) of Hankin's motif in one convex tile. theta_of(point) -> contact angle (rad)."""
    n = len(poly)
    rays = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        m = (a + b) / 2
        e = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-e[1], e[0]])                   # inward for a counter-clockwise polygon
        th = theta_of(m)
        rays.append((m, math.cos(th) * e + math.sin(th) * nrm, i))
        rays.append((m, -math.cos(th) * e + math.sin(th) * nrm, i))
    cand = []
    for i in range(len(rays)):
        for j in range(i + 1, len(rays)):
            (o1, d1, e1), (o2, d2, e2) = rays[i], rays[j]
            if e1 == e2:
                continue
            h = ray_hit(o1, d1, o2, d2)
            if h is None:
                w = o2 - o1
                if abs(w[0] * d1[1] - w[1] * d1[0]) < 1e-9 and np.dot(w, d1) > 0 and np.dot(d1, d2) < 0:
                    cand.append((float(np.linalg.norm(w)), i, j, (o1 + o2) / 2))
                continue
            s, t = h
            if s > 1e-9 and t > 1e-9:
                cand.append((s + t, i, j, o1 + s * d1))
    cand.sort(key=lambda c: c[0])
    used, segs = set(), []
    for cost, i, j, P in cand:
        if i in used or j in used:
            continue
        used |= {i, j}
        segs.append((rays[i][0], P))
        segs.append((rays[j][0], P))
    return segs, len(rays) - len(used)


def pattern(polys, theta_of):
    segs, unmatched, tile_of = [], 0, []
    for k, p in enumerate(polys):
        s, u = motif(p, theta_of)
        segs += s
        tile_of += [k] * len(s)
        unmatched += u
    return segs, unmatched, tile_of


# ---------------------------------------------------------------- strands and interlacing


def strands(segs):
    """Join segments into strands: at a contact point go straight on into the next tile (stop at the
    patch edge, where there is no next tile), at a star tip take the other segment. Each strand is a list of (segment, d) with d = 0 for a->b, 1 for b->a."""
    adj = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        adj[key(a)].append((i, 0))
        adj[key(b)].append((i, 1))
    seen = [False] * len(segs)

    def walk(i, at_end):
        out = []
        while True:
            node = segs[i][at_end]
            d_in = node - segs[i][1 - at_end]
            d_in = d_in / np.linalg.norm(d_in)
            opts = [(j, ej) for j, ej in adj[key(node)] if j != i]
            if not opts:
                return out
            best, bc = None, -2.0
            for j, ej in opts:
                v = segs[j][1 - ej] - node
                c = float(np.dot(d_in, v / np.linalg.norm(v)))
                if c > bc:
                    best, bc = (j, ej), c
            if at_end == 0 and bc < 1 - 1e-9:
                return out                      # a contact point with no tile across (patch edge)
            if at_end == 1 and len(opts) > 1 and bc < 1 - 1e-9:
                return out                      # two star tips on one point with no straight way on
            j, ej = best
            if seen[j]:
                return out                      # closed loop
            seen[j] = True
            out.append((j, ej))
            i, at_end = j, 1 - ej

    res = []
    for s0 in range(len(segs)):
        if seen[s0]:
            continue
        seen[s0] = True
        fwd = [(j, 0 if ej == 0 else 1) for j, ej in walk(s0, 1)]
        back = [(j, 1 if ej == 0 else 0) for j, ej in walk(s0, 0)]
        res.append(back[::-1] + [(s0, 0)] + fwd)
    return res


def seg_cross(p1, p2, p3, p4):
    d1, d2 = p2 - p1, p4 - p3
    h = ray_hit(p1, d1, p3, d2)
    if h is None:
        return None
    s, t = h
    if 1e-7 < s < 1 - 1e-7 and 1e-7 < t < 1 - 1e-7:
        return s, t
    return None


def crossings(segs, strand_list, tile_of):
    """Each crossing as ((strand, rank), (strand, rank), point) with rank = position along the strand."""
    where = {}
    for si, ch in enumerate(strand_list):
        for pos, (i, d) in enumerate(ch):
            where[i] = (si, pos, d)
    events = []                                            # (strand, sortkey, crossing id)
    pts = []
    # contact-point crossings: a node where two strands go straight through
    node_hits = defaultdict(list)
    for si, ch in enumerate(strand_list):
        for pos in range(len(ch) - 1):
            i, d = ch[pos]
            a, b = segs[i]
            node_hits[key(b if d == 0 else a)].append((si, pos + 1.0, b if d == 0 else a))
    for nk, hits in node_hits.items():
        if len(hits) == 2:
            cid = len(pts)
            pts.append(hits[0][2])
            for si, sk, _ in hits:
                events.append((si, sk, cid))
    # crossings inside a tile
    by_tile = defaultdict(list)
    for i, t in enumerate(tile_of):
        by_tile[t].append(i)
    for t, idx in by_tile.items():
        for u in range(len(idx)):
            for v in range(u + 1, len(idx)):
                i, j = idx[u], idx[v]
                h = seg_cross(*segs[i], *segs[j])
                if h is None:
                    continue
                cid = len(pts)
                pts.append(segs[i][0] + h[0] * (segs[i][1] - segs[i][0]))
                for seg, par in ((i, h[0]), (j, h[1])):
                    si, pos, d = where[seg]
                    events.append((si, pos + (par if d == 0 else 1 - par), cid))
    per = defaultdict(list)
    for si, sk, cid in events:
        per[si].append((sk, cid))
    ranks = defaultdict(list)
    for si, lst in per.items():
        lst.sort()
        for r, (_, cid) in enumerate(lst):
            ranks[cid].append((si, r))
    return ranks, pts


def interlace(ranks, n_strands):
    """Choose a start parity per strand so that every crossing has one strand over and one under.
    Returns (over map {crossing: strand}, number of crossings that could not be satisfied)."""
    adj = defaultdict(list)
    fixed_bad = 0
    for cid, rr in ranks.items():
        if len(rr) != 2:
            continue
        (sa, ra), (sb, rb) = rr
        need = (1 + ra + rb) % 2                         # p_a xor p_b must equal this
        if sa == sb:
            fixed_bad += need != 0
            continue
        adj[sa].append((sb, need))
        adj[sb].append((sa, need))
    par = {}
    bad = 0
    for s in range(n_strands):
        if s in par:
            continue
        par[s] = 0
        stack = [s]
        while stack:
            u = stack.pop()
            for v, need in adj[u]:
                want = par[u] ^ need
                if v not in par:
                    par[v] = want
                    stack.append(v)
                elif par[v] != want:
                    bad += 1
    over = {}
    for cid, rr in ranks.items():
        if len(rr) == 2:
            (sa, ra), (sb, rb) = rr
            over[cid] = (sa, ra) if (par.get(sa, 0) + ra) % 2 == 0 else (sb, rb)
    return over, bad // 2 + fixed_bad


# ---------------------------------------------------------------- render

BG = (14, 15, 20)


def to_px(p, ox, oy, sc):
    return (ox + sc * p[0], oy - sc * p[1])


def draw_lines(d, segs, ox, oy, sc, col, w=2, clip=None):
    for a, b in segs:
        pa, pb = to_px(a, ox, oy, sc), to_px(b, ox, oy, sc)
        d.line([pa, pb], fill=col, width=w)


def draw_straps(d, segs, strand_list, ranks, pts, over, ox, oy, sc, fill, edge, w=7, gap=None):
    gap = gap if gap is not None else 0.9 * w / sc
    under = defaultdict(list)                     # segment -> crossing points where it goes under
    where = {}
    for si, ch in enumerate(strand_list):
        for pos, (i, d0) in enumerate(ch):
            where[i] = si
    P = np.array(pts) if pts else np.zeros((0, 2))
    for i, (a, b) in enumerate(segs):
        si = where[i]
        L = np.linalg.norm(b - a)
        cuts = []
        if len(P):
            v = b - a
            t = ((P - a) @ v) / (L * L)
            dist = np.linalg.norm(a + t[:, None] * v - P, axis=1)
            for cid in np.nonzero((dist < 1e-6) & (t > -1e-6) & (t < 1 + 1e-6))[0]:
                rr = ranks.get(int(cid))
                if not rr or len(rr) != 2 or int(cid) not in over:
                    continue
                if over[int(cid)][0] != si or (rr[0][0] == rr[1][0] and over[int(cid)] != rr[0]):
                    cuts.append(float(t[cid]) * L)
        pieces, s0 = [], 0.0
        for c in sorted(cuts):
            if c - gap > s0:
                pieces.append((s0, c - gap))
            s0 = max(s0, c + gap)
        if s0 < L:
            pieces.append((s0, L))
        u = (b - a) / L
        for s, e in pieces:
            pa, pb = to_px(a + s * u, ox, oy, sc), to_px(a + e * u, ox, oy, sc)
            d.line([pa, pb], fill=edge, width=w + 4)
        for s, e in pieces:
            pa, pb = to_px(a + s * u, ox, oy, sc), to_px(a + e * u, ox, oy, sc)
            d.line([pa, pb], fill=fill, width=w)


def build(name, theta_of, nx, ny):
    polys, a1, a2 = tiling(name, nx, ny)
    segs, um, tile_of = pattern(polys, theta_of)
    st = strands(segs)
    ranks, pts = crossings(segs, st, tile_of)
    over, bad = interlace(ranks, len(st))
    return polys, segs, st, ranks, pts, over, bad, um


def render(out, seed=0):
    rng = np.random.default_rng(seed)
    W, H = 1000, 340
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    hue = float(rng.uniform(0, 1))
    gold = tuple(int(v) for v in (230, 190 + 30 * hue, 110))
    teal = (110, 205, 200)

    def panel(x0, x1):
        d.rectangle([x0, 0, x1, H], fill=BG)

    # A: 4.8.8 at 67.5 degrees, tiling ghosted underneath
    polys, segs, *_ = build("4.8.8", lambda m: 67.5 * D2R, 3, 3)
    sc = 50
    for p in polys:
        d.polygon([to_px(q, 125, 170, sc) for q in p], outline=(48, 50, 62))
    draw_lines(d, segs, 125, 170, sc, gold, 2)
    panel(245, 255)
    # B: 6.6.6 at 60 degrees, interlaced straps
    polys, segs, st, ranks, pts, over, bad, _ = build("6.6.6", lambda m: 60 * D2R, 4, 4)
    sub = Image.new("RGB", (240, H), BG)
    draw_straps(ImageDraw.Draw(sub), segs, st, ranks, pts, over, 120, 170, 46, teal, BG, w=6)
    img.paste(sub, (255, 0))
    # C: 3.12.12 at 60 degrees, interlaced
    polys, segs, st, ranks, pts, over, bad, _ = build("3.12.12", lambda m: 60 * D2R, 3, 3)
    sub = Image.new("RGB", (240, H), BG)
    draw_straps(ImageDraw.Draw(sub), segs, st, ranks, pts, over, 120, 170, 34, gold, BG, w=5)
    img.paste(sub, (505, 0))
    # D: parquet deformation on 4.8.8, theta about 25 -> 65 degrees left to right
    polys, segs, *_ = build("4.8.8", lambda m: (45 + 22.5 * math.tanh(m[0] / 3)) * D2R, 3, 3)
    sub = Image.new("RGB", (240, H), BG)
    draw_lines(ImageDraw.Draw(sub), segs, 120, 170, 28, teal, 2)
    img.paste(sub, (755, 0))
    img.save(out)
    return img


# ---------------------------------------------------------------- self-test


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 the four tilings fill the plane: tile area per lattice cell = cell area, every inner edge shared
    rows, ok1 = [], True
    for name in ("4.4.4.4", "6.6.6", "4.8.8", "3.12.12"):
        polys, a1, a2 = tiling(name, 2, 2)
        cell = abs(a1[0] * a2[1] - a1[1] * a2[0])
        M = np.linalg.inv(np.stack([a1, a2], 1))
        tot = 0.0
        for p in polys:
            f = M @ p.mean(0)
            if -1e-9 <= f[0] < 1 - 1e-9 and -1e-9 <= f[1] < 1 - 1e-9:
                tot += area(p)
        cnt = defaultdict(int)
        for p in polys:
            for i in range(len(p)):
                cnt[key((p[i] + p[(i + 1) % len(p)]) / 2)] += 1
        lens = [np.linalg.norm(p[i] - p[(i + 1) % len(p)]) for p in polys for i in range(len(p))]
        inner = [k for p in polys if np.linalg.norm(p.mean(0)) < 1.2 for k in
                 (key((p[i] + p[(i + 1) % len(p)]) / 2) for i in range(len(p)))]
        ok1 &= abs(tot - cell) < 1e-9 and all(cnt[k] == 2 for k in inner) and np.ptp(lens) < 1e-9
        rows.append(f"{name} {tot:.4f}/{cell:.4f}")
    check("the four tilings cover the plane with unit edges and shared edges", ok1, "; ".join(rows))

    # 2 regular n-gon: the rays meet on the vertex lines at the predicted distance
    worst = 0.0
    for n in (4, 6, 8, 12):
        poly = reg(0, 0, n, circ(n), math.pi / n)
        a, phi = 1 / (2 * math.tan(math.pi / n)), math.pi / n
        for th_deg in (20, 45, 67.5, 80):
            th = th_deg * D2R
            segs, um = motif(poly, lambda m: th)
            s = a * math.sin(phi) / math.cos(th - phi)
            dpred = (a - s * math.sin(th)) / math.cos(phi)
            tips = {key(b, 1e-6) for _, b in segs}
            dist = [math.hypot(k[0] * 1e-6, k[1] * 1e-6) for k in tips]
            worst = max(worst, max(abs(x - dpred) for x in dist))
            worst = max(worst, um * 1.0)
    check("regular n-gon: rays pair into an n-point star, tips at d = (a - s sin theta)/cos phi", worst < 1e-5,
          f"n = 4, 6, 8, 12 at 20/45/67.5/80 degrees, largest gap {worst:.1e}, no rays left over")

    # 3 theta -> 0 puts the tips on the vertices, theta -> 90 degrees pulls them to the centre
    poly = reg(0, 0, 8, circ(8), math.pi / 8)
    t0 = max(np.linalg.norm(b) for _, b in motif(poly, lambda m: 1e-4)[0])
    t90 = max(np.linalg.norm(b) for _, b in motif(poly, lambda m: 89.9 * D2R)[0])
    check("theta near 0 reaches the vertices, near 90 degrees the centre", abs(t0 - circ(8)) < 1e-3 and t90 < 1e-2,
          f"octagon tips at {t0:.4f} (circumradius {circ(8):.4f}) and {t90:.4f}")

    # 4 Kaplan's figure-3 angles leave no ray unmatched and every meeting point inside its tile
    rows, ok4 = [], True
    for name, angs in (("4.8.8", (22.5, 45, 67.5)), ("3.12.12", (35, 60, 75)), ("6.6.6", (30, 60)),
                       ("4.4.4.4", (30, 45, 60))):
        polys, _, _ = tiling(name, 1, 1)
        for ang in angs:
            segs, um, tile_of = pattern(polys, lambda m, g=ang: g * D2R)
            inside = True
            for (a, b), t in zip(segs, tile_of):
                p = polys[t]
                for i in range(len(p)):
                    e = p[(i + 1) % len(p)] - p[i]
                    if e[0] * (b - p[i])[1] - e[1] * (b - p[i])[0] < -1e-9:
                        inside = False
            ok4 &= um == 0 and inside
            rows.append(f"{name}@{ang}:{um}")
    check("Kaplan's example angles: every ray matched, every meeting point inside its tile", ok4,
          "unmatched " + ", ".join(rows))

    # 5 strands run straight through every contact point (the X)
    polys, segs, st, ranks, pts, over, bad, _ = build("4.8.8", lambda m: 67.5 * D2R, 2, 2)
    bent = 0
    for ch in st:
        for (i, di), (j, dj) in zip(ch, ch[1:]):
            a, b = segs[i]
            end = b if di == 0 else a
            u = (b - a) if di == 0 else (a - b)
            a2, b2 = segs[j]
            v = (b2 - a2) if dj == 0 else (a2 - b2)
            cosang = float(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v)))
            mids = {key((p[k] + p[(k + 1) % len(p)]) / 2) for p in polys for k in range(len(p))}
            if key(end) in mids and cosang < 1 - 1e-9:
                bent += 1
    check("strands pass straight through every contact point", bent == 0,
          f"{len(st)} strands from {len(segs)} segments, {bent} bends at contact points")

    # 6 every node is degree 2 or a 4-way crossing (no loose ends inside the patch)
    deg = defaultdict(int)
    for a, b in segs:
        deg[key(a)] += 1
        deg[key(b)] += 1
    inner = [k for k in deg if math.hypot(k[0] * 1e-6, k[1] * 1e-6) < 4.0]
    ok6 = all(deg[k] in (2, 4) for k in inner)
    check("inside the patch every node has degree 2 (star tip) or 4 (crossing)", ok6,
          f"{sum(deg[k] == 2 for k in inner)} tips, {sum(deg[k] == 4 for k in inner)} crossings, others "
          f"{sum(deg[k] not in (2, 4) for k in inner)}")

    # 7 the octagon motif at 67.5 degrees has 8-fold rotational symmetry
    poly = reg(0, 0, 8, circ(8), math.pi / 8)
    segs8, _ = motif(poly, lambda m: 67.5 * D2R)
    S = {(key(a, 1e-6), key(b, 1e-6)) for a, b in segs8}
    c, s_ = math.cos(math.pi / 4), math.sin(math.pi / 4)
    Rm = np.array([[c, -s_], [s_, c]])
    S2 = {(key(Rm @ a, 1e-6), key(Rm @ b, 1e-6)) for a, b in segs8}
    check("octagon motif is unchanged by a 45-degree turn", S == S2, f"{len(segs8)} segments map onto themselves")

    # 8 over-under interlacing is consistent on all four tilings
    rows, ok8 = [], True
    for name, ang in (("4.4.4.4", 45), ("6.6.6", 60), ("4.8.8", 67.5), ("3.12.12", 60)):
        _, segs_, st_, ranks_, pts_, over_, bad_, _ = build(name, lambda m, g=ang: g * D2R, 2, 2)
        n_cross = sum(len(r) == 2 for r in ranks_.values())
        ok8 &= bad_ == 0 and n_cross > 0
        rows.append(f"{name}@{ang}: {n_cross} crossings, {bad_} conflicts")
    check("strands can go alternately over and under with no conflict", ok8, "; ".join(rows))

    # 9 with greedy pairing on regular tiles every crossing sits on a tile edge (the contact X)
    rows, total = [], 0
    for name in ("4.4.4.4", "6.6.6", "4.8.8", "3.12.12"):
        polys, _, _ = tiling(name, 0, 0)
        n_in = 0
        for th in (22.5, 30, 45, 60, 67.5, 75, 80):
            segs_, _, tile_ = pattern(polys, lambda m, g=th: g * D2R)
            by = defaultdict(list)
            for i, t in enumerate(tile_):
                by[t].append(i)
            n_in += sum(1 for idx in by.values() for u in range(len(idx)) for v in range(u + 1, len(idx))
                        if seg_cross(*segs_[idx[u]], *segs_[idx[v]]))
        total += n_in
        rows.append(f"{name} {n_in}")
    check("greedy pairing joins neighbouring edges, so no lines cross inside a tile", total == 0,
          "crossings inside tiles over 7 angles: " + ", ".join(rows))

    # 10 parquet deformation: theta set by each contact point's x, the same on both sides of the X
    th_of = lambda m: (45 + 22.5 * math.tanh(m[0] / 3)) * D2R
    polys, segs, st, ranks, pts, over, bad, um = build("4.8.8", th_of, 4, 2)
    angs = []
    mids = {}
    for p in polys:
        for k in range(len(p)):
            e = p[(k + 1) % len(p)] - p[k]
            mids[key((p[k] + p[(k + 1) % len(p)]) / 2)] = e / np.linalg.norm(e)
    for a_, b_ in segs:
        e = mids[key(a_)]
        v = (b_ - a_) / np.linalg.norm(b_ - a_)
        angs.append((a_[0], math.degrees(math.acos(min(1, abs(float(np.dot(v, e))))))))
    angs = np.array(angs)
    left, right = angs[angs[:, 0] < -6, 1].mean(), angs[angs[:, 0] > 6, 1].mean()
    _, _, _, _, _, _, _, um_sq = build("4.4.4.4", th_of, 4, 2)
    check("parquet deformation on 4.8.8: the angle drifts across the plane with every ray paired",
          um == 0 and bad == 0 and left < 30 and right > 60 and um_sq > 0,
          f"mean angle {left:.1f} degrees on the left, {right:.1f} on the right, {um} unpaired, {bad} conflicts;"
          f" the same ramp on squares leaves {um_sq} rays unpaired")

    # 11 render
    a = render(f"{tmp}/is_a.png")
    b = render(f"{tmp}/is_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="islamic_star.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
