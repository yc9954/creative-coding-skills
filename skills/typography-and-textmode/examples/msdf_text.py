"""Multi-channel signed distance fields (MSDF) for text, written from scratch.

A glyph outline (TrueType quadratics, read with fontTools) becomes a small RGB "field" texture.
Each edge of the outline gets a colour (two of the three channels); each channel stores the
signed pseudo-distance to the nearest edge of its own colour. At draw time the texture is
sampled bilinearly, the median of R, G, B gives a distance whose 0.5 level keeps sharp corners,
and `screenPxRange * (sd - 0.5) + 0.5` gives an anti-aliased edge one screen pixel wide at any
magnification. A plain single-channel SDF of the same size rounds every corner.

Pieces, in order:
  outline()      fontTools glyph -> contours of quadratic segments (lines = degenerate quads)
  colour_edges() corner detection + channel colouring (each edge >= 2 channels, edges meeting
                 at a corner share exactly one channel)
  fields()       per texel: true SDF, pseudo SDF (all edges white) and MSDF
  render()       bilinear sampling, median, screen-pixel-range anti-aliasing (the fragment
                 shader logic, in numpy)

Checks (python3 msdf_text.py --out /tmp/msdf.png prints one PASS line each):
  1 colouring rules hold for every contour of "AMSDF&"
  2 median sign matches an exact inside test at every texel > 0.5 px from the outline
  3 MSDF keeps convex corners: worst gap between corner vertex and drawn shape >= 3x smaller than SDF
  4 near corners the SDF misses at least 4x more pixels than the MSDF
  5 away from corners both agree with the outline (straight edges and curves are fine in both)
  6 concave corners are sharp too (corners closer than 1.5 texels to another are reported, not judged)
  7 8-bit storage moves the edge by at most half a quantisation step
  8 the anti-aliased edge stays about one screen pixel wide at 4x, 8x and 16x magnification
  9 error correction removes every MSDF-only artefact (wrong side > 0.3 texel where the SDF is right)
 10 render is deterministic (same bytes twice)
"""
import argparse, io, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from matplotlib.path import Path as MPath

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "SpaceGrotesk[wght].ttf")

RED, GREEN, BLUE = 1, 2, 4
YELLOW, MAGENTA, CYAN, WHITE = RED | GREEN, RED | BLUE, GREEN | BLUE, 7


# ---------------------------------------------------------------- outline
class QuadPen(BasePen):
    """Collects contours as lists of quadratic segments (p0, p1, p2)."""

    def __init__(self, glyphset):
        super().__init__(glyphset)
        self.contours, self.cur, self.start, self.last = [], None, None, None

    def _moveTo(self, p):
        self.cur, self.start, self.last = [], np.array(p, float), np.array(p, float)

    def _lineTo(self, p):
        p = np.array(p, float)
        if np.linalg.norm(p - self.last) > 1e-9:
            self.cur.append((self.last, (self.last + p) / 2, p))
        self.last = p

    def _qCurveToOne(self, c, p):
        p, c = np.array(p, float), np.array(c, float)
        self.cur.append((self.last, c, p))
        self.last = p

    def _curveToOne(self, c1, c2, p):  # cubic fonts: split into 4 quads (approximation)
        p0, c1, c2, p3 = self.last, np.array(c1, float), np.array(c2, float), np.array(p, float)
        cub = lambda t: ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * p3
        dcub = lambda t: 3 * ((1 - t) ** 2) * (c1 - p0) + 6 * (1 - t) * t * (c2 - c1) + 3 * t * t * (p3 - c2)
        for i in range(4):
            a, b = i / 4, (i + 1) / 4
            A, B = cub(a), cub(b)
            ctrl = (A + dcub(a) * (b - a) / 2 + B - dcub(b) * (b - a) / 2) / 2
            self.cur.append((A, ctrl, B))
        self.last = p3

    def _closePath(self):
        if np.linalg.norm(self.last - self.start) > 1e-9:
            self._lineTo(tuple(self.start))
        if self.cur:
            self.contours.append(self.cur)
        self.cur = None

    _endPath = _closePath


def outline(font, ch):
    gs = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    pen = QuadPen(gs)
    gs[name].draw(pen)
    return pen.contours, gs[name].width


def bez(seg, t):
    p0, p1, p2 = seg
    t = np.asarray(t)[..., None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


def dbez(seg, t):
    p0, p1, p2 = seg
    t = np.asarray(t)[..., None]
    return 2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


def end_dirs(seg):
    p0, p1, p2 = seg
    d0 = p1 - p0 if np.linalg.norm(p1 - p0) > 1e-9 else p2 - p0
    d1 = p2 - p1 if np.linalg.norm(p2 - p1) > 1e-9 else p2 - p0
    return unit(d0), unit(d1)


def split(seg, t):
    p0, p1, p2 = seg
    a, b = p0 + (p1 - p0) * t, p1 + (p2 - p1) * t
    m = a + (b - a) * t
    return (p0, a, m), (m, b, p2)


# ---------------------------------------------------------------- colouring
ISOLATED = 1.5  # texels between corners; closer pairs (tiny flats at a notch) can't be resolved
ART_MARGIN = 0.3  # texels: a wrong side farther than this from the outline is an artefact
CROSS_T = math.sin(3.0)  # msdfgen's default corner angle of 3 rad: corner if turn > ~8.1 deg


def is_corner(a_out, b_in):
    return np.dot(a_out, b_in) <= 0 or abs(a_out[0] * b_in[1] - a_out[1] * b_in[0]) > CROSS_T


def colour_edges(contours):
    """Returns (contours, colours, corners). Contours may be re-split so that every contour
    has at least 3 edges; corners[k][i] is True when edge i starts at a corner."""
    out_c, out_col, out_corner = [], [], []
    cycle = [CYAN, MAGENTA, YELLOW]
    for segs in contours:
        segs = list(segs)
        while len(segs) < 3:  # one or two edges: split the longest (msdfgen also splits)
            k = max(range(len(segs)), key=lambda i: np.linalg.norm(segs[i][2] - segs[i][0]))
            a, b = split(segs[k], 0.5)
            segs[k:k + 1] = [a, b]
        n = len(segs)
        dirs = [end_dirs(s) for s in segs]
        corner = [is_corner(dirs[i - 1][1], dirs[i][0]) for i in range(n)]
        ci = [i for i in range(n) if corner[i]]
        if not ci:
            cols = [WHITE] * n
        elif len(ci) == 1:  # teardrop: three colours along the contour, starting at the corner
            s = ci[0]
            cols = [0] * n
            for j in range(n):
                third = min(2, (3 * j) // n)
                cols[(s + j) % n] = [MAGENTA, WHITE, YELLOW][third]
        else:  # switch colour at each corner; last spline must differ from the first
            s = ci[0]
            cols, k = [0] * n, -1
            for j in range(n):
                i = (s + j) % n
                if corner[i]:
                    k += 1
                cols[i] = cycle[k % 3]
            m = len(ci)
            if m % 3 == 1:
                last = ci[-1]
                i = last
                while True:
                    cols[i] = cycle[1]
                    i = (i + 1) % n
                    if i == s:
                        break
        out_c.append(segs)
        out_col.append(cols)
        out_corner.append(corner)
    return out_c, out_col, out_corner


def colouring_ok(contours, colours, corners):
    bad = 0
    for segs, cols, corner in zip(contours, colours, corners):
        n = len(segs)
        for i in range(n):
            if bin(cols[i]).count("1") < 2:
                bad += 1
            if corner[i] and bin(cols[i] & cols[i - 1]).count("1") != 1:
                bad += 1
    return bad


# ---------------------------------------------------------------- distances
def closest(P, segs, K=24, newton=5):
    """For points P (N,2) and segments, returns t (N,E), point B (N,E,2), true distance (N,E)."""
    S = np.array([[s[0], s[1], s[2]] for s in segs])  # (E,3,2)
    ts = np.linspace(0, 1, K)
    w = np.stack([(1 - ts) ** 2, 2 * (1 - ts) * ts, ts * ts], 1)  # (K,3)
    samp = np.einsum("kj,ejd->ekd", w, S)  # (E,K,2)
    d2 = ((P[:, None, None, :] - samp[None]) ** 2).sum(-1)  # (N,E,K)
    t = ts[d2.argmin(-1)]  # (N,E)
    p0, p1, p2 = S[None, :, 0], S[None, :, 1], S[None, :, 2]
    A, Bv = p1 - p0, p2 - 2 * p1 + p0
    for _ in range(newton):
        tt = t[..., None]
        B = (1 - tt) ** 2 * p0 + 2 * (1 - tt) * tt * p1 + tt * tt * p2
        dB = 2 * A + 2 * tt * Bv
        ddB = 2 * Bv
        r = B - P[:, None, :]
        f = (r * dB).sum(-1)
        fp = (dB * dB).sum(-1) + (r * ddB).sum(-1)
        step = np.where(np.abs(fp) > 1e-12, f / np.where(fp == 0, 1, fp), 0)
        t = np.clip(t - step, 0, 1)
    tt = t[..., None]
    B = (1 - tt) ** 2 * p0 + 2 * (1 - tt) * tt * p1 + tt * tt * p2
    dist = np.linalg.norm(B - P[:, None, :], axis=-1)
    return t, B, dist, S


def signed_dists(P, segs, sign_flip):
    """True signed distance, pseudo signed distance and tie-break value, all (N,E)."""
    t, B, dist, S = closest(P, segs)
    p0, p1, p2 = S[None, :, 0], S[None, :, 1], S[None, :, 2]
    tt = t[..., None]
    dB = 2 * (p1 - p0) + 2 * tt * (p2 - 2 * p1 + p0)
    dn = dB / np.maximum(np.linalg.norm(dB, axis=-1, keepdims=True), 1e-12)
    r = P[:, None, :] - B
    cr = dn[..., 0] * r[..., 1] - dn[..., 1] * r[..., 0]
    sgn = np.where(cr >= 0, 1.0, -1.0) * sign_flip
    true_sd = sgn * dist
    rn = r / np.maximum(np.linalg.norm(r, axis=-1, keepdims=True), 1e-12)
    tie = np.abs((dn * rn).sum(-1))  # |cos| between edge direction and point vector
    # pseudo-distance: past an endpoint, distance to the tangent line extended from it
    d0 = np.array([end_dirs(s)[0] for s in segs])[None]
    d1 = np.array([end_dirs(s)[1] for s in segs])[None]
    v0, v1 = P[:, None, :] - p0, P[:, None, :] - p2
    before = (t <= 1e-9) & ((v0 * d0).sum(-1) < 0)
    after = (t >= 1 - 1e-9) & ((v1 * d1).sum(-1) > 0)
    perp0 = (d0[..., 0] * v0[..., 1] - d0[..., 1] * v0[..., 0]) * sign_flip
    perp1 = (d1[..., 0] * v1[..., 1] - d1[..., 1] * v1[..., 0]) * sign_flip
    pseudo = np.where(before, perp0, np.where(after, perp1, true_sd))
    return true_sd, pseudo, tie, dist


def pick(dist, tie, mask):
    """Nearest edge by true distance among `mask` edges; ties go to the more orthogonal edge."""
    d = np.where(mask[None], dist, np.inf)
    mn = d.min(1, keepdims=True)
    cand = d <= mn + 1e-7 * (1 + mn)
    return np.where(cand, tie, np.inf).argmin(1)


def inside_test(P, contours):
    """Exact-enough even-odd inside test on finely flattened contours."""
    ins = np.zeros(len(P), bool)
    for segs in contours:
        pts = np.concatenate([bez(s, np.linspace(0, 1, 64, endpoint=False)) for s in segs])
        ins ^= MPath(pts, closed=True).contains_points(P)
    return ins


def boundary_dist(P, contours):
    segs = [s for c in contours for s in c]
    return closest(P, segs)[2].min(1)


class Glyph:
    def __init__(self, font, ch, size, pxrange):
        cs, self.advance = outline(font, ch)
        upm = font["head"].unitsPerEm
        self.ch, self.size, self.pxrange = ch, size, pxrange
        self.scale = size / upm  # font units -> texels
        allp = np.concatenate([np.array([s[0] for s in c]) for c in cs])
        self.lo = allp.min(0)
        hi = allp.max(0)
        pad = pxrange / self.scale
        self.origin = self.lo - pad  # font units at texel (0,0) corner
        self.W = int(math.ceil((hi[0] - self.lo[0]) * self.scale + 2 * pxrange)) + 1
        self.H = int(math.ceil((hi[1] - self.lo[1]) * self.scale + 2 * pxrange)) + 1
        self.contours, self.colours, self.corners = colour_edges(cs)

    def to_font(self, xy_texel):  # texel coords (x right, y down from top) -> font units
        x = self.origin[0] + xy_texel[..., 0] / self.scale
        y = self.origin[1] + (self.H - xy_texel[..., 1]) / self.scale
        return np.stack([x, y], -1)

    def corner_points(self, convex=None):
        pts = []
        for segs, corner in zip(self.contours, self.corners):
            for i, c in enumerate(corner):
                if not c:
                    continue
                a, b = end_dirs(segs[i - 1])[1], end_dirs(segs[i])[0]
                turn = a[0] * b[1] - a[1] * b[0]
                pts.append((segs[i][0], turn))
        return pts

    def fields(self):
        ys, xs = np.mgrid[0:self.H, 0:self.W] + 0.5
        P = self.to_font(np.stack([xs.ravel(), ys.ravel()], -1))
        segs = [s for c in self.contours for s in c]
        cols = np.array([c for cl in self.colours for c in cl])
        # orientation: inside must be positive; calibrate once from an exact inside test
        tsd, psd, tie, dist = signed_dists(P, segs, 1.0)
        e = pick(dist, tie, np.ones(len(segs), bool))
        sdf = tsd[np.arange(len(P)), e]
        ins = inside_test(P, self.contours)
        flip = 1.0 if np.mean((sdf > 0) == ins) > 0.5 else -1.0
        tsd, psd = tsd * flip, psd * flip
        sdf = tsd[np.arange(len(P)), e]
        psdf = psd[np.arange(len(P)), e]
        msdf = np.zeros((len(P), 3))
        for ch, bit in enumerate([RED, GREEN, BLUE]):
            m = (cols & bit) > 0
            ec = pick(dist, tie, m)
            msdf[:, ch] = psd[np.arange(len(P)), ec]
        k = self.scale  # font units -> texels
        enc = lambda d: 0.5 + d * k / self.pxrange
        sh = (self.H, self.W)
        self.inside = ins.reshape(sh)
        self.bdist = (dist.min(1) * k).reshape(sh)
        self.raw = enc(msdf).reshape(sh + (3,))
        self.sdf_enc = enc(sdf).reshape(sh)
        return enc(sdf).reshape(sh), enc(psdf).reshape(sh), self.correct(self.raw.copy())

    def artefacts(self, field, margin=ART_MARGIN):
        """Probe points on a 1/8-texel grid where the MSDF lands on the wrong side of the outline
        by more than `margin` texels although a plain SDF of the same size gets it right. Errors
        the SDF shares are resolution limits (a notch narrower than a texel) that flattening
        can't fix. Only points where MSDF and SDF disagree need the exact geometry test."""
        ys, xs = (np.mgrid[1:8 * self.H, 1:8 * self.W] + 0.0) / 8
        rec = median3(bilinear(field, xs, ys)) > 0.5
        ref = bilinear(self.sdf_enc, xs, ys) > 0.5
        cand = rec != ref
        bad = np.zeros_like(cand)
        if cand.any():
            P = self.to_font(np.stack([xs[cand], ys[cand]], -1))
            ins = inside_test(P, self.contours)
            bd = boundary_dist(P, self.contours) * self.scale
            bad[cand] = (rec[cand] != ins) & (bd > margin)
        return bad, xs, ys

    def correct(self, field, passes=16):
        """Simplified error correction in the spirit of msdfgen's exact-distance check: wherever
        the interpolated median lands on the wrong side of the outline by more than ART_MARGIN
        texels, the one texel that pulls hardest (bilinear weight x how far its channels sit from
        their median) is flattened to its median, so it acts like a plain SDF texel there.
        Repeats until clean; flattening fewer texels keeps more corners sharp."""
        self.flattened = 0
        for _ in range(passes):
            bad, xs, ys = self.artefacts(field)
            if not bad.any():
                break
            m = median3(field)
            dev = np.abs(field - m[..., None]).max(-1)
            fx, fy = np.clip(xs[bad] - 0.5, 0, self.W - 1), np.clip(ys[bad] - 0.5, 0, self.H - 1)
            x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
            tx, ty = fx - x0, fy - y0
            best, bx, by = np.full(len(fx), -1.0), x0.copy(), y0.copy()
            for dx in (0, 1):
                for dy in (0, 1):
                    xx, yy = np.minimum(x0 + dx, self.W - 1), np.minimum(y0 + dy, self.H - 1)
                    wgt = (tx if dx else 1 - tx) * (ty if dy else 1 - ty)
                    sc = wgt * dev[yy, xx]
                    upd = sc > best
                    best, bx, by = np.where(upd, sc, best), np.where(upd, xx, bx), np.where(upd, yy, by)
            hit = np.zeros((self.H, self.W), bool)
            hit[by, bx] = True
            field[hit] = m[hit][:, None]
            self.flattened += int(hit.sum())
        return field


# ---------------------------------------------------------------- rendering
def median3(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return np.maximum(np.minimum(r, g), np.minimum(np.maximum(r, g), b))


def bilinear(field, xs, ys):
    """GL_LINEAR with clamp-to-edge; xs, ys in texel units (texel centres at k + 0.5)."""
    H, W = field.shape[:2]
    x, y = np.clip(xs - 0.5, 0, W - 1), np.clip(ys - 0.5, 0, H - 1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, W - 1), np.minimum(y0 + 1, H - 1)
    fx, fy = x - x0, y - y0
    if field.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return ((field[y0, x0] * (1 - fx) + field[y0, x1] * fx) * (1 - fy)
            + (field[y1, x0] * (1 - fx) + field[y1, x1] * fx) * fy)


def render(field, pxrange, scale, region=None):
    """Draw the field magnified by `scale`: returns (sd, opacity) on the screen grid."""
    H, W = field.shape[:2]
    x0, y0, x1, y1 = region if region else (0, 0, W, H)
    nx, ny = int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))
    sx = x0 + (np.arange(nx) + 0.5) / scale
    sy = y0 + (np.arange(ny) + 0.5) / scale
    X, Y = np.meshgrid(sx, sy)
    s = bilinear(field, X, Y)
    sd = median3(s) if s.ndim == 3 else s
    spr = max(pxrange * scale, 1.0)  # screenPxRange, never below 1
    return sd, np.clip(spr * (sd - 0.5) + 0.5, 0, 1), X, Y


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="msdf_text.png")
    ap.add_argument("--text", default="AMSDF&")
    ap.add_argument("--size", type=float, default=32.0, help="em size in field texels")
    ap.add_argument("--pxrange", type=float, default=4.0)
    a = ap.parse_args()
    font = TTFont(FONT)
    glyphs = [Glyph(font, c, a.size, a.pxrange) for c in a.text]
    ok = True

    def check(n, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), n, msg)
        ok &= bool(cond)

    # 1 colouring
    bad = sum(colouring_ok(g.contours, g.colours, g.corners) for g in glyphs)
    ncorner = sum(sum(c) for g in glyphs for c in g.corners)
    nedge = sum(len(c) for g in glyphs for c in g.contours)
    check(1, bad == 0, f"colouring: {nedge} edges, {ncorner} corners, {bad} rule breaks")

    F = {}
    for g in glyphs:
        F[g.ch] = g.fields()

    # 2 sign at texels
    tot = wrong = 0
    for g in glyphs:
        sdf, psdf, msdf = F[g.ch]
        far = g.bdist > 0.5
        tot += far.sum()
        wrong += ((median3(msdf) > 0.5) != g.inside)[far].sum() + ((sdf > 0.5) != g.inside)[far].sum()
    check(2, wrong == 0, f"median and SDF signs match the inside test at {tot} texels > 0.5 px out ({wrong} wrong)")

    # 3-6 reconstruction at 8x against exact geometry
    S = 8
    names = ("sdf", "psdf", "msdf")
    gap = {k: {"convex": [], "concave": [], "close": []} for k in names}
    near = dict.fromkeys(names, 0)
    away = dict.fromkeys(names, 0)
    npx_near = 0
    for g in glyphs:
        res = {}
        for name, fld in zip(names, F[g.ch]):
            sd, op, X, Y = render(fld, a.pxrange, S)
            res[name] = sd > 0.5
        P = g.to_font(np.stack([X.ravel(), Y.ravel()], -1))
        truth = inside_test(P, g.contours).reshape(X.shape)
        bd = boundary_dist(P, g.contours).reshape(X.shape) * g.scale  # texels
        cps = g.corner_points()
        cxy = np.array([[(p[0] - g.origin[0]) * g.scale, g.H - (p[1] - g.origin[1]) * g.scale] for p, _ in cps])
        dcs = np.hypot(X[..., None] - cxy[:, 0], Y[..., None] - cxy[:, 1])  # (h,w,C)
        pair = np.hypot(cxy[:, None, 0] - cxy[None, :, 0], cxy[:, None, 1] - cxy[None, :, 1])
        np.fill_diagonal(pair, np.inf)
        isolated = pair.min(1) >= ISOLATED
        dc = dcs.min(-1)
        ncm = dc < 2.0
        npx_near += ncm.sum()
        for name in names:
            mis = res[name] != truth
            near[name] += (mis & ncm).sum()
            away[name] += (mis & (dc > 3.0) & (bd > 0.15)).sum()
            for c in range(len(cps)):
                d = dcs[..., c]
                r = d < 1.5
                kind = "concave" if truth[r].mean() > 0.5 else "convex"
                if not isolated[c]:
                    kind = "close"  # two corners closer than ISOLATED texels: a sub-texel feature
                # corner gap: how far the corner vertex is from the reconstructed boundary on the
                # far side (rounded convex corners have no ink near the vertex, concave ones fill in)
                lab = res[name] if kind == "convex" else ~res[name]
                gp = d[lab].min() if lab.any() else 9.0
                gap[name][kind].append(gp)
    floor = 0.5 * math.sqrt(2) / S  # half a screen pixel diagonal, in texels
    w = {k: max(gap[k]["convex"]) for k in names}
    wc = {k: max(gap[k]["concave"]) for k in names}
    nconvex, nconcave = len(gap["msdf"]["convex"]), len(gap["msdf"]["concave"])
    check(3, w["msdf"] * 3 <= w["sdf"],
          f"{nconvex} convex corners, worst gap to the vertex (texels): SDF {w['sdf']:.3f}, pseudo-SDF {w['psdf']:.3f}, "
          f"MSDF {w['msdf']:.3f} (pixel floor {floor:.3f})")
    check(4, near["msdf"] * 4 <= near["sdf"],
          f"wrong pixels within 2 texels of corners at 8x: SDF {near['sdf']}, MSDF {near['msdf']} (of {npx_near})")
    check(5, away["sdf"] == 0 and away["msdf"] == 0,
          f"wrong pixels > 3 texels from corners and > 0.15 texel from the outline: SDF {away['sdf']}, MSDF {away['msdf']}")
    sharp = {k: sum(v <= 0.2 for v in gap[k]["concave"]) for k in names}
    med = {k: float(np.median(gap[k]["concave"])) for k in names}
    check(6, nconcave > 0 and med["msdf"] * 2 <= med["sdf"] and sharp["msdf"] >= 2 * max(sharp["sdf"], 1),
          f"{nconcave} concave corners, gap <= 0.2 texel: SDF {sharp['sdf']}, MSDF {sharp['msdf']}; median gap "
          f"SDF {med['sdf']:.3f}, MSDF {med['msdf']:.3f}; worst SDF {wc['sdf']:.3f}, MSDF {wc['msdf']:.3f} (next to corrected texels); "
          f"{len(gap['msdf']['close'])} corners < {ISOLATED} texels from another (sub-texel flats) worst MSDF "
          f"{max(gap['msdf']['close'] or [0]):.3f}, not judged")

    # 7 8-bit storage, measured where the distance matters (near the edge)
    g = glyphs[1]
    _, _, msdf = F[g.ch]
    stored = np.clip(msdf, 0, 1)  # what a texture holds; distances beyond pxrange saturate
    q = np.round(stored * 255) / 255
    sd_f, _, X, Y = render(stored, a.pxrange, S)
    sd_q, _, _, _ = render(q, a.pxrange, S)
    band = np.abs(sd_f - 0.5) < 0.25
    shift = np.abs(sd_f - sd_q)[band].max() * a.pxrange  # texels
    check(7, shift <= 0.5 * a.pxrange / 255 + 1e-9,
          f"8-bit storage moves the edge by <= {shift:.4f} texels (half a step: {0.5 * a.pxrange / 255:.4f})")

    # 8 AA width along a horizontal line through the middle of the field
    widths = []
    for sc in (4, 8, 16):
        _, op, _, _ = render(msdf, a.pxrange, sc)
        row = op[op.shape[0] // 2]
        trans = (row > 0.02) & (row < 0.98)
        runs, cur = [], 0
        for v in trans:
            if v:
                cur += 1
            elif cur:
                runs.append(cur)
                cur = 0
        widths.append(max(runs) if runs else 0)
    check(8, all(1 <= w_ <= 2 for w_ in widths), f"anti-aliased edge width at 4x/8x/16x: {widths} screen px")

    # 9 error correction
    before = sum(int(g.artefacts(g.raw)[0].sum()) for g in glyphs)
    after = sum(int(g.artefacts(F[g.ch][2])[0].sum()) for g in glyphs)
    flat = sum(g.flattened for g in glyphs)
    tex = sum(g.W * g.H for g in glyphs)
    check(9, before > 0 and after == 0,
          f"MSDF-only artefact probes (wrong side > {ART_MARGIN} texel, SDF right): {before} before correction, {after} after; "
          f"{flat} of {tex} texels flattened")

    # ---------------- picture
    img = build_picture(glyphs, F, a.pxrange)
    buf1 = io.BytesIO()
    img.save(buf1, "PNG")
    img2 = build_picture(glyphs, F, a.pxrange)
    buf2 = io.BytesIO()
    img2.save(buf2, "PNG")
    check(10, buf1.getvalue() == buf2.getvalue(), "picture is byte-identical on a second build")
    img.save(a.out)
    fw = sum(g.W for g in glyphs)
    print(f"msdf_text: '{a.text}' fields {fw}x{max(g.H for g in glyphs)} texels total, pxrange {a.pxrange} -> {a.out}")
    sys.exit(0 if ok else 1)


def build_picture(glyphs, F, pxrange):
    W, H = 1200, 760
    img = Image.new("RGB", (W, H), (246, 244, 238))
    d = ImageDraw.Draw(img)
    ink = np.array([22, 24, 32], float)
    paper = np.array([246, 244, 238], float)
    # row 1: raw MSDF textures, nearest-neighbour x4
    x = 20
    for g in glyphs:
        _, _, msdf = F[g.ch]
        tex = (np.clip(msdf, 0, 1) * 255).astype(np.uint8)
        im = Image.fromarray(tex).resize((g.W * 4, g.H * 4), Image.NEAREST)
        img.paste(im, (x, 20))
        x += g.W * 4 + 8
    # row 2: the word drawn from the fields at 6x, placed by advance width on one baseline
    S6 = 6
    canvas = np.zeros((300, W))
    pen, base = 20.0, 250
    for g in glyphs:
        _, _, msdf = F[g.ch]
        _, op, _, _ = render(msdf, pxrange, S6)
        left = int(round(pen + g.origin[0] * g.scale * S6))
        top = int(round(base - (g.origin[1] + g.H / g.scale) * g.scale * S6))
        h_, w_ = op.shape
        canvas[top:top + h_, left:left + w_] = np.maximum(canvas[top:top + h_, left:left + w_], op[:300 - top, :W - left])
        pen += g.advance * g.scale * S6
    rgb = paper * (1 - canvas[..., None]) + ink * canvas[..., None]
    img.paste(Image.fromarray(rgb.astype(np.uint8)), (0, 170))
    # row 3: corner close-up of 'M' at 24x, SDF vs MSDF, outline overlaid
    g = glyphs[1]
    sdf, _, msdf = F[g.ch]
    cx, cy = 4.0, 4.0  # top-left area of M
    region = (cx, cy, cx + 12, cy + 9)
    for k, (name, fld) in enumerate((("SDF", sdf), ("MSDF", msdf))):
        _, op, X, Y = render(fld, pxrange, 24, region)
        rgb = paper * (1 - op[..., None]) + ink * op[..., None]
        tile = Image.fromarray(rgb.astype(np.uint8))
        td = ImageDraw.Draw(tile)
        for segs in g.contours:
            pts = np.concatenate([bez(s, np.linspace(0, 1, 16)) for s in segs])
            px = [((p[0] - g.origin[0]) * g.scale - region[0]) * 24 for p in pts]
            py = [(g.H - (p[1] - g.origin[1]) * g.scale - region[1]) * 24 for p in pts]
            td.line(list(zip(px, py)), fill=(220, 40, 60), width=2)
        img.paste(tile, (20 + k * 590, 760 - tile.height - 20))
        d.text((28 + k * 590, 760 - tile.height - 14), name, fill=(220, 40, 60))
    return img


if __name__ == "__main__":
    main()
