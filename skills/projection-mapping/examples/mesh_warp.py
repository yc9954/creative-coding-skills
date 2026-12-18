"""Mesh warp the way MadMapper and Resolume Arena expose it: four perspective corners, then a grid of
warp points inside them in Linear or Bezier mode, with tangent handles that can be linked or unlinked,
grid lines that can be added or removed, and a Precision setting for how finely the curve is tessellated.

What the docs say (MadMapper "Mesh Warping" guide, Resolume "Output Transformation" article):
  - Resolume: the four large corner points do perspective warping, which keeps content scale correct on an
    angled surface; the four smaller points inside them do Linear warping, which does not correct for
    perspective but can take more points horizontally and vertically; switching to Bezier gives each point
    two extra handles for curves. MadMapper: a Perspective checkbox for the quad, Alt+click adds a warp point,
    Delete or "Remove Horizontal/Vertical" removes, a grid can be made from subdivision counts, a Bezier
    checkbox shows tangent handles, unlinking tangents breaks continuity, higher Precision adds polygons.
Our reading (neither page gives the maths): the mesh lives in the unit square and the corner homography is
applied after it; Bezier cells are bicubic patches whose edge controls are the nodes' handles, and whose
inner controls are the bilinear surface's plus the handles' change from their default (1/3 of the edge),
so Bezier with untouched handles is exactly the Linear surface; Precision = k x k sub-quads per cell.

  python3 mesh_warp.py --selftest [--out mesh_warp.png]
"""
import argparse, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pmlib import homography, apply_h

cross2 = lambda a, b: a[0] * b[1] - a[1] * b[0]
B3 = lambda t: np.array([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3])


class Mesh:
    def __init__(self, cols=3, rows=3, us=None, vs=None):
        self.us = np.array(us if us is not None else np.linspace(0, 1, cols))   # parameter of each column
        self.vs = np.array(vs if vs is not None else np.linspace(0, 1, rows))
        U, V = np.meshgrid(self.us, self.vs)
        self.P = np.stack([U, V], -1).astype(float)          # P[r, c] = node position (unit square)
        self.mode, self.H = 'linear', np.eye(3)
        self.reset_handles()

    def reset_handles(self):
        R, C = self.P.shape[:2]
        self.h = {}                                           # (r, c, dir) -> offset; dir in +u -u +v -v
        for r in range(R):
            for c in range(C):
                for d, (dr, dc) in {'+u': (0, 1), '-u': (0, -1), '+v': (1, 0), '-v': (-1, 0)}.items():
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < R and 0 <= cc < C: self.h[(r, c, d)] = (self.P[rr, cc] - self.P[r, c]) / 3
        self.linked = {}

    def default_handle(self, r, c, d):
        dr, dc = {'+u': (0, 1), '-u': (0, -1), '+v': (1, 0), '-v': (-1, 0)}[d]
        return (self.P[r + dr, c + dc] - self.P[r, c]) / 3

    def set_handle(self, r, c, d, vec, linked=True):
        """Linked: the opposite handle turns to point the other way and keeps its length (G1)."""
        vec = np.asarray(vec, float); self.h[(r, c, d)] = vec
        opp = {'+u': '-u', '-u': '+u', '+v': '-v', '-v': '+v'}[d]
        if linked and (r, c, opp) in self.h:
            L = np.linalg.norm(self.h[(r, c, opp)]); self.h[(r, c, opp)] = -vec / np.linalg.norm(vec) * L

    def move_node(self, r, c, xy): self.P[r, c] = xy; self.reset_handles()

    def set_perspective(self, corners):
        self.H = homography([(0, 0), (1, 0), (1, 1), (0, 1)], corners)

    # --- evaluation -------------------------------------------------------------------------------------
    def _cell(self, u, v):
        c = min(max(np.searchsorted(self.us, u, 'right') - 1, 0), len(self.us) - 2)
        r = min(max(np.searchsorted(self.vs, v, 'right') - 1, 0), len(self.vs) - 2)
        s = (u - self.us[c]) / (self.us[c + 1] - self.us[c]); t = (v - self.vs[r]) / (self.vs[r + 1] - self.vs[r])
        return r, c, s, t

    def controls(self, r, c):
        P00, P01, P10, P11 = self.P[r, c], self.P[r, c + 1], self.P[r + 1, c], self.P[r + 1, c + 1]
        bil = lambda s, t: P00 * (1 - s) * (1 - t) + P01 * s * (1 - t) + P10 * (1 - s) * t + P11 * s * t
        K = np.array([[bil(i / 3, j / 3) for i in range(4)] for j in range(4)])   # K[j, i], j along v
        dh = lambda rr, cc, d: self.h[(rr, cc, d)] - self.default_handle(rr, cc, d)
        corners = {(0, 0): (r, c, '+u', '+v'), (0, 3): (r, c + 1, '-u', '+v'),
                   (3, 0): (r + 1, c, '+u', '-v'), (3, 3): (r + 1, c + 1, '-u', '-v')}
        for (j, i), (rr, cc, du, dv) in corners.items():
            iu = 1 if i == 0 else 2; jv = 1 if j == 0 else 2
            K[j, iu] += dh(rr, cc, du); K[jv, i] += dh(rr, cc, dv); K[jv, iu] += dh(rr, cc, du) + dh(rr, cc, dv)
        return K

    def local(self, u, v):
        r, c, s, t = self._cell(u, v)
        if self.mode == 'linear':
            P00, P01, P10, P11 = self.P[r, c], self.P[r, c + 1], self.P[r + 1, c], self.P[r + 1, c + 1]
            return P00 * (1 - s) * (1 - t) + P01 * s * (1 - t) + P10 * (1 - s) * t + P11 * s * t
        return np.einsum('j,i,jik->k', B3(t), B3(s), self.controls(r, c))

    def __call__(self, u, v): return apply_h(self.H, [self.local(u, v)])[0]

    def tessellated(self, u, v, k):
        """What a renderer with Precision k draws: k x k bilinear sub-quads per cell."""
        r, c, s, t = self._cell(u, v)
        a, b = min(int(s * k), k - 1), min(int(t * k), k - 1)
        uu = lambda x: self.us[c] + (self.us[c + 1] - self.us[c]) * x / k
        vv = lambda y: self.vs[r] + (self.vs[r + 1] - self.vs[r]) * y / k
        Q = [[self(uu(a + i), vv(b + j)) for i in (0, 1)] for j in (0, 1)]
        ls, lt = s * k - a, t * k - b
        return Q[0][0] * (1 - ls) * (1 - lt) + Q[0][1] * ls * (1 - lt) + Q[1][0] * (1 - ls) * lt + Q[1][1] * ls * lt

    def insert_column(self, u):
        """Alt+click style: a new column at parameter u, placed on the current (linear) surface."""
        assert self.mode == 'linear'
        newP = np.stack([np.array([self.local(u, v) for v in self.vs])], 1)
        c = np.searchsorted(self.us, u)
        self.P = np.concatenate([self.P[:, :c], newP, self.P[:, c:]], 1); self.us = np.insert(self.us, c, u)
        self.reset_handles()

    def remove_column(self, c):
        self.P = np.delete(self.P, c, 1); self.us = np.delete(self.us, c); self.reset_handles()


def target(u, v):
    """A curved band: a horizontal half-cylinder seen from the front (x bends with sin, y squeezed)."""
    a = (u - 0.5) * math.pi * 0.9
    return np.array([0.5 + 0.48 * math.sin(a), 0.1 + 0.8 * v + 0.12 * math.cos(a)])


def target_du(u, v):
    a = (u - 0.5) * math.pi * 0.9
    return np.array([0.48 * math.cos(a), -0.12 * math.sin(a)]) * math.pi * 0.9


def fit(mode, n=4):
    m = Mesh(n, 2); m.mode = mode
    for c, u in enumerate(m.us):
        for r, v in enumerate(m.vs): m.P[r, c] = target(u, v)
    m.reset_handles()
    if mode == 'bezier':
        du = 1 / (n - 1)
        for c, u in enumerate(m.us):
            for r, v in enumerate(m.vs):
                tg = target_du(u, v) * du / 3
                if c < n - 1: m.h[(r, c, '+u')] = tg
                if c > 0: m.h[(r, c, '-u')] = -tg
    return m


def max_err(m, f, N=41):
    return max(np.linalg.norm(m(u, v) - f(u, v)) for u in np.linspace(0, 1, N) for v in np.linspace(0, 1, 9))


def selftest():
    res = []
    def ck(name, ok): res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name)
    W = 1000.0
    trap = [(200, 100), (800, 100), (950, 700), (50, 700)]
    m = Mesh(2, 2); m.set_perspective(trap)
    lin = Mesh(2, 2)
    for (r, c), xy in zip([(0, 0), (0, 1), (1, 1), (1, 0)], trap): lin.P[r, c] = xy
    lin.reset_handles()
    pc, lc = m(0.5, 0.5), lin(0.5, 0.5)
    A, Bq, Cc, D = [np.array(p, float) for p in trap]
    t = cross2(Bq - A, D - Bq) / cross2(Cc - A, D - Bq); diag = A + t * (Cc - A)
    ck('perspective corners: centre lands on the diagonals\' crossing %s, linear corners on the mean %s'
       % (np.round(pc).tolist(), np.round(lc).tolist()), np.allclose(pc, diag, atol=1e-6)
       and np.allclose(lc, np.mean(trap, 0)) and np.linalg.norm(pc - lc) > 50)
    ds = [m(s, s) for s in np.linspace(0, 1, 9)]; dl = [lin(s, s) for s in np.linspace(0, 1, 9)]
    off = lambda pts: max(abs(cross2(pts[-1] - pts[0], p - pts[0])) / np.linalg.norm(pts[-1] - pts[0]) for p in pts)
    ck('source diagonal stays straight under perspective (%.1e px), bends under linear (%.0f px)' % (off(ds), off(dl)),
       off(ds) < 1e-6 and off(dl) > 20)
    g = Mesh(4, 3); rng = np.random.default_rng(2)
    g.P += rng.normal(0, 0.04, g.P.shape); g.reset_handles()
    pts = [(u, v) for u in np.linspace(0, 1, 17) for v in np.linspace(0, 1, 13)]
    a = np.array([g.local(u, v) for u, v in pts]); g.mode = 'bezier'
    b = np.array([g.local(u, v) for u, v in pts])
    ck('Bezier with untouched handles equals Linear on an uneven grid (max %.1e)' % abs(a - b).max(), abs(a - b).max() < 1e-12)
    corners_ok = all(np.allclose(g.local(g.us[c], g.vs[r]), g.P[r, c]) for r in range(3) for c in range(4))
    ck('every warp point is hit exactly in Bezier mode', corners_ok)
    e = 1e-6
    def tang(mm, r, c):
        u, v = mm.us[c], mm.vs[r]
        return mm.local(u + e, v) - mm.local(u, v), mm.local(u, v) - mm.local(u - e, v)
    k = Mesh(4, 3); k.mode = 'bezier'; k.set_handle(1, 1, '+u', [0.05, 0.12], linked=True)
    tp, tm = tang(k, 1, 1); ang_l = math.degrees(math.acos(np.dot(tp, tm) / np.linalg.norm(tp) / np.linalg.norm(tm)))
    k2 = Mesh(4, 3); k2.mode = 'bezier'; k2.set_handle(1, 1, '+u', [0.05, 0.12], linked=False)
    tp, tm = tang(k2, 1, 1); ang_u = math.degrees(math.acos(np.dot(tp, tm) / np.linalg.norm(tp) / np.linalg.norm(tm)))
    ck('linked tangents stay continuous across the point (%.1e deg), unlinked break (%.0f deg)' % (ang_l, ang_u),
       ang_l < 1e-3 and ang_u > 30)
    base = Mesh(4, 3); base.mode = 'bezier'
    far = [(0.9, 0.9), (0.95, 0.1), (0.85, 0.6)]
    ck('a handle edit changes only the cells that touch its point', all(np.allclose(k.local(u, v), base.local(u, v))
       for u, v in far) and not np.allclose(k.local(0.45, 0.6), base.local(0.45, 0.6)))
    seam = [(g.us[1], v) for v in np.linspace(0, 1, 11)]
    gl = Mesh(4, 3); gl.P = g.P.copy(); gl.reset_handles()
    jump = max(np.linalg.norm(gl.local(u - 1e-9, v) - gl.local(u + 1e-9, v)) for u, v in seam)
    ck('no gap across a cell seam (%.1e)' % jump, jump < 1e-6)
    ins = Mesh(3, 3); ins.P = g.P[:, :3].copy(); ins.reset_handles(); before = np.array([ins.local(u, v) for u, v in pts])
    ins.insert_column(0.3); after = np.array([ins.local(u, v) for u, v in pts])
    ok_ins = ins.P.shape[1] == 4 and abs(before - after).max() < 1e-12
    ins.remove_column(1)
    ck('adding a column on the Linear surface changes nothing; removing it restores the grid',
       ok_ins and ins.P.shape[1] == 3 and np.allclose(ins.us, [0, 0.5, 1]))
    fb = fit('bezier'); fl = fit('linear')
    errs = [max(np.linalg.norm(fb.tessellated(u, v, kk) - fb(u, v)) for u in np.linspace(0, 1, 41) for v in (0.0, 0.5, 1.0))
            for kk in (1, 2, 4, 8)]
    ck('Precision 1/2/4/8: tessellation error %s px on 1000 px falls about 4x per doubling'
       % [round(float(x) * W, 2) for x in errs], all(a > 3 * b for a, b in zip(errs, errs[1:])))
    eb, el = max_err(fb, target), max_err(fl, target)
    ck('curved band with 4x2 points: Bezier error %.1f px vs Linear %.1f px (1000 px)' % (eb * W, el * W), eb * 8 < el)
    def jac_min(mm):
        out = []
        for u in np.linspace(0.01, 0.99, 25):
            for v in np.linspace(0.01, 0.99, 25):
                du = mm(u + 1e-5, v) - mm(u, v); dv = mm(u, v + 1e-5) - mm(u, v); out.append(du[0] * dv[1] - du[1] * dv[0])
        return min(out)
    ck('no fold-over: Jacobian keeps one sign on the perspective, linear and Bezier demos',
       jac_min(m) > 0 and jac_min(fl) > 0 and jac_min(fb) > 0)
    return res


def render(out):
    from PIL import Image, ImageDraw
    Wd, Hd = 1000, 340
    im = Image.new('RGB', (Wd, Hd), (14, 16, 22)); d = ImageDraw.Draw(im)
    persp = Mesh(2, 2); persp.set_perspective([(0.18, 0.12), (0.82, 0.12), (0.98, 0.92), (0.02, 0.92)])
    panels = [('perspective corners (grid 10 x 23)', persp, (10, 23)),
              ('Linear, 4 x 2 points', fit('linear'), (10, 6)), ('Bezier, 4 x 2 points', fit('bezier'), (10, 6))]
    for i, (name, mm, (nc, nr)) in enumerate(panels):
        ox, oy, S = 15 + i * 330, 30, 300
        P = lambda p: (ox + p[0] * S, oy + p[1] * S * 0.95)
        d.text((ox, 8), name, fill=(200, 200, 210))
        if i:
            tl = [P(target(u, v)) for u in np.linspace(0, 1, 60) for v in (0.0, 1.0)]
            d.line([P(target(u, 0)) for u in np.linspace(0, 1, 60)], fill=(70, 70, 85), width=5)
            d.line([P(target(u, 1)) for u in np.linspace(0, 1, 60)], fill=(70, 70, 85), width=5)
        for c in np.linspace(0, 1, nc + 1):
            d.line([P(mm(c, v)) for v in np.linspace(0, 1, 40)], fill=(90, 170, 255))
        for r in np.linspace(0, 1, nr + 1):
            d.line([P(mm(u, r)) for u in np.linspace(0, 1, 80)], fill=(250, 200, 90))
        if i:
            for (r, c, dd), hv in mm.h.items():
                if mm.mode == 'bezier' and dd in ('+u', '-u'):
                    a, b = P(mm.P[r, c]), P(mm.P[r, c] + hv); d.line([a, b], fill=(240, 120, 200), width=2)
            for r in range(mm.P.shape[0]):
                for c in range(mm.P.shape[1]):
                    x, y = P(mm.P[r, c]); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(240, 240, 240))
    d.text((15, 322), 'grey: surface edge to fit; white: warp points; pink: Bezier handles', fill=(150, 150, 160))
    im.save(out)
    return im


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--selftest', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args()
    if a.selftest:
        r = selftest()
        if a.out:
            from PIL import ImageStat
            im1 = render(a.out); im2 = render(a.out + '.2.png')
            same = im1.tobytes() == im2.tobytes(); os.remove(a.out + '.2.png')
            sd = max(ImageStat.Stat(im1).stddev)
            print(('PASS ' if same else 'FAIL ') + 'render is deterministic'); r.append(same)
            print(('PASS ' if sd > 10 else 'FAIL ') + 'render is not blank (stddev %.1f)' % sd); r.append(sd > 10)
        print('%d/%d checks passed' % (sum(r), len(r)))
        sys.exit(0 if all(r) else 1)
    elif a.out: render(a.out)
