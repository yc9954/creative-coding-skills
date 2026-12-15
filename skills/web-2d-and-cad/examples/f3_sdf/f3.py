#!/usr/bin/env python3
"""F3-style "form from function" modeller: live-coded signed distance functions -> preview + OBJ/STL.

F3 (Reza Ali, Mac App Store 2016-2020) built 3D forms from signed distance functions instead of
polygons, with booleans, blends, morphs and per-material regions, live coding with immediate feedback,
and OBJ/STL export for rendering and 3D printing. F3 itself is not available; this is our own small
engine on the same model, written from scratch with NumPy only:

  scene file (Python)  ->  Shape tree (primitives, booleans, smooth blend, morph, twist, materials)
                       ->  sphere-traced preview PNG (material colours, soft light)
                       ->  marching tetrahedra mesh  ->  ASCII STL (z-up) + OBJ/MTL (y-up, one group per material)

A scene file defines PARAMS (dict), BOUNDS (half size of the meshing box) and scene(P, f3) returning
a Shape. `--watch` re-runs the file whenever it is saved, which is the live-coding loop.

usage:
  f3.py scene.f3.py --png out.png --stl out.stl --obj out.obj [--res 96] [--set key=value ...]
  f3.py scene.f3.py --watch --png out.png          # re-render on every save (Ctrl-C to stop)
  f3.py --selftest [--sheet out.png]
"""
import argparse, math, sys, time
from pathlib import Path
import numpy as np
from PIL import Image

# ---------------------------------------------------------------- shapes
class Shape:
    """fn(p: (N,3)) -> (d: (N,), mat: (N,) int). d < 0 inside."""
    def __init__(self, fn): self.fn = fn
    def __call__(self, p): return self.fn(np.asarray(p, dtype=np.float64))
    def d(self, p): return self(p)[0]
    # operators read like F3's combine / subtract / intersect
    def __or__(self, o): return union(self, o)
    def __sub__(self, o): return subtract(self, o)
    def __and__(self, o): return intersect(self, o)

def _prim(f): return Shape(lambda p: (f(p), np.zeros(len(p), dtype=np.int32)))
def length(v): return np.sqrt(np.sum(v * v, axis=-1))

def sphere(r): return _prim(lambda p: length(p) - r)
def box(b, r=0.0):
    b = np.asarray(b, float) - r
    def f(p):
        q = np.abs(p) - b
        return length(np.maximum(q, 0)) + np.minimum(np.max(q, axis=1), 0) - r
    return _prim(f)
def torus(R, r): return _prim(lambda p: length(np.stack([length(p[:, [0, 2]]) - R, p[:, 1]], 1)) - r)
def cylinder(r, h):
    def f(p):
        d = np.stack([length(p[:, [0, 2]]) - r, np.abs(p[:, 1]) - h], 1)
        return np.minimum(np.max(d, 1), 0) + length(np.maximum(d, 0))
    return _prim(f)
def gyroid(scale, thickness):
    # not an exact distance: divided by its gradient bound so sphere tracing stays safe
    def f(p):
        q = p * scale
        g = np.sin(q[:, 0]) * np.cos(q[:, 1]) + np.sin(q[:, 1]) * np.cos(q[:, 2]) + np.sin(q[:, 2]) * np.cos(q[:, 0])
        return (np.abs(g) - thickness) / (scale * 1.733)
    return _prim(f)

def union(a, b):
    def f(p):
        (da, ma), (db, mb) = a(p), b(p)
        return np.minimum(da, db), np.where(da <= db, ma, mb)
    return Shape(f)
def subtract(a, b):
    def f(p):
        (da, ma), (db, _) = a(p), b(p)
        return np.maximum(da, -db), ma
    return Shape(f)
def intersect(a, b):
    def f(p):
        (da, ma), (db, _) = a(p), b(p)
        return np.maximum(da, db), ma
    return Shape(f)
def blend(a, b, k):
    """Polynomial smooth union (k = blend radius). Material goes to the nearer shape."""
    def f(p):
        (da, ma), (db, mb) = a(p), b(p)
        h = np.clip(0.5 + 0.5 * (db - da) / k, 0, 1)
        return db + (da - db) * h - k * h * (1 - h), np.where(h >= 0.5, ma, mb)
    return Shape(f)
def morph(a, b, t):
    """Linear interpolation of the two fields: t=0 is a, t=1 is b."""
    def f(p):
        (da, ma), (db, mb) = a(p), b(p)
        return (1 - t) * da + t * db, (ma if t < 0.5 else mb)
    return Shape(f)
def move(s, x, y, z): return Shape(lambda p: s(p - np.array([x, y, z])))
def scale(s, k):
    def f(p):
        d, m = s(p / k); return d * k, m
    return Shape(f)
def rotate_y(s, a):
    c, si = math.cos(a), math.sin(a)
    return Shape(lambda p: s(np.stack([c * p[:, 0] + si * p[:, 2], p[:, 1], -si * p[:, 0] + c * p[:, 2]], 1)))
def twist(s, k):
    """Twist around y by k radians per unit height. Not distance-preserving: the result is scaled
    by a Lipschitz bound so sphere tracing and the mesher stay correct."""
    def f(p):
        a = k * p[:, 1]; c, si = np.cos(a), np.sin(a)
        q = np.stack([c * p[:, 0] - si * p[:, 2], p[:, 1], si * p[:, 0] + c * p[:, 2]], 1)
        d, m = s(q)
        return d / math.sqrt(1 + (k * 1.5) ** 2), m
    return Shape(f)
def shell(s, t):
    def f(p):
        d, m = s(p); return np.abs(d) - t, m
    return Shape(f)
def paint(s, mat):
    def f(p):
        d, _ = s(p); return d, np.full(len(p), mat, dtype=np.int32)
    return Shape(f)

# ---------------------------------------------------------------- mesher: marching tetrahedra
# Each grid cube is split into 6 tetrahedra around its main diagonal (corner 0 -> corner 7, Kuhn
# split). Every cube face is then cut along the same diagonal as its neighbour's face, so the
# triangles meet edge to edge and a closed surface comes out watertight. Vertices live on grid edges
# and are shared through a key built from the two grid points, which welds the mesh exactly.
_CORNER = np.array([[(c >> 0) & 1, (c >> 1) & 1, (c >> 2) & 1] for c in range(8)])
_KUHN = [(0, 1, 3, 7), (0, 1, 5, 7), (0, 2, 3, 7), (0, 2, 6, 7), (0, 4, 5, 7), (0, 4, 6, 7)]
_ALT = [(1, 0, 2, 6), (1, 0, 4, 6), (1, 3, 2, 6), (1, 3, 7, 6), (1, 5, 4, 6), (1, 5, 7, 6)]  # other diagonal

def _case_table():
    table = {}
    for m in range(16):
        ins = [i for i in range(4) if m >> i & 1]; out = [i for i in range(4) if not m >> i & 1]
        if len(ins) in (0, 4): table[m] = []
        elif len(ins) == 1: table[m] = [[(ins[0], o) for o in out]]
        elif len(ins) == 3: table[m] = [[(out[0], i) for i in ins]]
        else:
            (i, j), (k, l) = ins, out
            table[m] = [[(i, k), (i, l), (j, l)], [(i, k), (j, l), (j, k)]]
    return table
_CASES = _case_table()

def mesh(shape, bounds, res, split='kuhn'):
    """Return (V (n,3), F (m,3), face material (m,)). split='alternate' mirrors the split in every
    other cube, which is the classic mistake (mismatched face diagonals); it is kept as a control."""
    n = res + 1
    ax = np.linspace(-bounds, bounds, n)
    G = np.stack(np.meshgrid(ax, ax, ax, indexing='ij'), -1).reshape(-1, 3)
    val = shape.d(G).reshape(n, n, n)
    val[val == 0] = 1e-12                       # no vertex exactly on the surface
    ii, jj, kk = np.meshgrid(np.arange(res), np.arange(res), np.arange(res), indexing='ij')
    base = np.stack([ii.ravel(), jj.ravel(), kk.ravel()], 1)
    gid = lambda c: ((base[:, 0] + c[0]) * n + base[:, 1] + c[1]) * n + base[:, 2] + c[2]
    cid = np.stack([gid(_CORNER[c]) for c in range(8)], 1)          # (cells, 8) global grid ids
    flat = val.ravel(); P = G
    odd = (base.sum(1) % 2 == 1) if split == 'alternate' else np.zeros(len(base), bool)
    tri_keys, tri_t = [], []
    for tets, sel in ((_KUHN, ~odd), (_ALT, odd)):
        if not sel.any(): continue
        for tet in tets:
            ids = cid[sel][:, tet]                                   # (cells, 4)
            v = flat[ids]
            code = ((v < 0) * (1 << np.arange(4))).sum(1)
            for m, tris in _CASES.items():
                if not tris: continue
                rows = ids[code == m]
                if not len(rows): continue
                for tri in tris:
                    a = np.stack([rows[:, e[0]] for e in tri], 1); b = np.stack([rows[:, e[1]] for e in tri], 1)
                    lo, hi = np.minimum(a, b), np.maximum(a, b)
                    tri_keys.append(lo * n ** 3 + hi); tri_t.append((a, b))
    if not tri_keys: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0, int)
    keys = np.concatenate(tri_keys)
    A = np.concatenate([t[0] for t in tri_t]); B = np.concatenate([t[1] for t in tri_t])
    uk, first, inv = np.unique(keys.ravel(), return_index=True, return_inverse=True)
    a, b = A.ravel()[first], B.ravel()[first]
    fa, fb = flat[a], flat[b]
    t = (fa / (fa - fb))[:, None]
    V = P[a] + t * (P[b] - P[a])
    F = inv.reshape(-1, 3).copy()
    # orient every triangle from its tetrahedron: the normal must point from the inside end of an
    # edge to its outside end. This is exact at sharp CSG creases, where the field gradient is not.
    a0, b0 = A[:, 0], B[:, 0]
    outdir = np.where((flat[a0] < 0)[:, None], P[b0] - P[a0], P[a0] - P[b0])
    # measured on edge midpoints, which never make a degenerate triangle (the interpolated vertices can)
    mid = (P[A] + P[B]) / 2
    nrm = np.cross(mid[:, 1] - mid[:, 0], mid[:, 2] - mid[:, 0])
    flip = np.sum(nrm * outdir, 1) < 0
    F[flip] = F[flip][:, [0, 2, 1]]
    keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F = F[keep]
    return V, F, shape(V[F].mean(1))[1]

def mesh_stats(V, F):
    """Watertight = every undirected edge in exactly 2 faces and every directed edge once."""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    nV = len(V) + 1
    dk = e[:, 0] * nV + e[:, 1]
    uk = np.minimum(e[:, 0], e[:, 1]) * nV + np.maximum(e[:, 0], e[:, 1])
    _, uc = np.unique(uk, return_counts=True); _, dc = np.unique(dk, return_counts=True)
    vol = np.sum(np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]]))) / 6
    return {'faces': len(F), 'verts': len(V), 'open_edges': int(np.sum(uc != 2)),
            'reversed_edges': int(np.sum(dc != 1)), 'watertight': bool(np.all(uc == 2) and np.all(dc == 1)),
            'volume': float(vol), 'euler': int(len(V) - len(uc) + len(F))}

def write_stl(path, V, F, name='f3', zup=True):
    # scenes are y-up (like F3's viewport); slicers and printing tools expect z-up, so STL is rotated
    # +90 degrees about x: (x, y, z) -> (x, -z, y). A rotation keeps volume and face orientation.
    if zup: V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
    with open(path, 'w') as fh:
        fh.write(f'solid {name}\n')
        for tri in V[F]:
            nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0]); nrm /= (np.linalg.norm(nrm) or 1)
            fh.write(f' facet normal {nrm[0]:.6e} {nrm[1]:.6e} {nrm[2]:.6e}\n  outer loop\n')
            for v in tri: fh.write(f'   vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}\n')
            fh.write('  endloop\n endfacet\n')
        fh.write(f'endsolid {name}\n')

PALETTE = [(0.93, 0.47, 0.30), (0.24, 0.42, 0.78), (0.95, 0.80, 0.35), (0.35, 0.68, 0.48), (0.85, 0.85, 0.82)]

def write_obj(path, V, F, M):
    path = Path(path); mtl = path.with_suffix('.mtl')
    with open(mtl, 'w') as fh:
        for m in sorted(set(M.tolist())):
            r, g, b = PALETTE[m % len(PALETTE)]
            fh.write(f'newmtl mat{m}\nKd {r:.3f} {g:.3f} {b:.3f}\n\n')
    with open(path, 'w') as fh:
        fh.write(f'mtllib {mtl.name}\n')
        for v in V: fh.write(f'v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n')
        for m in sorted(set(M.tolist())):
            fh.write(f'g mat{m}\nusemtl mat{m}\n')
            for f in F[M == m] + 1: fh.write(f'f {f[0]} {f[1]} {f[2]}\n')

# ---------------------------------------------------------------- preview: sphere tracing
def render(shape, size=360, dist=3.6, yaw=0.6, pitch=0.35, steps=128, bg=(0.965, 0.953, 0.925)):
    s = size
    y, x = np.mgrid[0:s, 0:s]
    u = (x + 0.5) / s * 2 - 1; v = 1 - (y + 0.5) / s * 2
    cam = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)]) * dist
    fw = -cam / np.linalg.norm(cam); rt = np.cross(fw, [0, 1, 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
    rd = fw + 0.55 * (u.ravel()[:, None] * rt + v.ravel()[:, None] * up)
    rd /= np.linalg.norm(rd, axis=1, keepdims=True)
    t = np.zeros(len(rd)); hit = np.zeros(len(rd), bool); alive = np.ones(len(rd), bool)
    for _ in range(steps):
        idx = np.nonzero(alive)[0]
        if not len(idx): break
        d = shape.d(cam + rd[idx] * t[idx, None])
        t[idx] += d
        h = d < 1e-3 * (1 + t[idx]); hit[idx[h]] = True
        alive[idx[h | (t[idx] > dist * 2.5)]] = False
    img = np.tile(np.array(bg), (len(rd), 1))
    idx = np.nonzero(hit)[0]
    if len(idx):
        p = cam + rd[idx] * t[idx, None]
        d0, mat = shape(p)
        e = 1e-3
        n = np.stack([shape.d(p + dd) - shape.d(p - dd) for dd in np.eye(3) * e], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        L = np.array([0.5, 0.8, 0.4]); L /= np.linalg.norm(L)
        dif = np.clip(n @ L, 0, 1)
        ao = np.clip(1 - 3 * sum((0.08 * k - shape.d(p + n * 0.08 * k)) / 2 ** k for k in range(1, 5)), 0.2, 1)
        base = np.array(PALETTE)[mat % len(PALETTE)]
        rim = np.clip(1 + np.sum(n * rd[idx], 1), 0, 1) ** 3
        img[idx] = base * (0.28 + 0.72 * dif[:, None]) * ao[:, None] + 0.15 * rim[:, None]
    return Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8).reshape(s, s, 3))

# ---------------------------------------------------------------- scene files (live coding)
def load_scene(path, overrides=None):
    src = Path(path).read_text()
    ns = {'__name__': 'f3_scene', 'math': math, 'np': np}
    exec(compile(src, str(path), 'exec'), ns)
    P = dict(ns.get('PARAMS', {})); P.update(overrides or {})
    return ns['scene'](P, sys.modules[__name__]), float(ns.get('BOUNDS', 1.5)), P

def run_once(args, overrides):
    t0 = time.time()
    shape, bounds, P = load_scene(args.scene, overrides)
    if args.png: render(shape, args.size).save(args.png)
    st = None
    if args.stl or args.obj:
        V, F, M = mesh(shape, bounds, args.res)
        st = mesh_stats(V, F)
        if args.stl: write_stl(args.stl, V, F)
        if args.obj: write_obj(args.obj, V, F, M)
        st['materials'] = sorted(set(M.tolist()))
    print(f'{Path(args.scene).name}: {P} -> {st if st else "preview only"} ({time.time() - t0:.2f}s)', flush=True)
    return st

# ---------------------------------------------------------------- self-test
def selftest(sheet=None):
    ok = True
    def check(name, cond, info=''):
        nonlocal ok; ok &= bool(cond); print(f"{'OK  ' if cond else 'FAIL'} {name} {info}")
    # 1 sphere: watertight, volume, vertices on the surface
    V, F, _ = mesh(sphere(1.0), 1.25, 64); st = mesh_stats(V, F)
    err = abs(st['volume'] / (4 / 3 * math.pi) - 1)
    check('sphere r=1 res 64 watertight', st['watertight'], f"({st['faces']} faces, Euler {st['euler']})")
    check('sphere Euler characteristic 2', st['euler'] == 2)
    check('sphere volume within 1%', err < 0.01, f'(volume {st["volume"]:.4f}, error {err * 100:.2f}%)')
    check('sphere vertices on the surface', np.max(np.abs(length(V) - 1)) < 0.01, f'(max |r-1| {np.max(np.abs(length(V) - 1)):.4f})')
    # 2 torus: genus 1 -> Euler 0, volume 2 pi^2 R r^2
    V, F, _ = mesh(torus(0.8, 0.3), 1.25, 80); st = mesh_stats(V, F)
    want = 2 * math.pi ** 2 * 0.8 * 0.09
    check('torus watertight, Euler 0 (one hole)', st['watertight'] and st['euler'] == 0, f"(Euler {st['euler']})")
    check('torus volume within 1.5%', abs(st['volume'] / want - 1) < 0.015, f'({st["volume"]:.4f} vs {want:.4f})')
    # 3 boolean: box minus sphere (sharp edges cost a little volume)
    s = box([0.8, 0.8, 0.8]) - sphere(1.0)
    V, F, _ = mesh(s, 1.0, 96); st = mesh_stats(V, F)
    cap = math.pi * (1 - 0.8) ** 2 * (3 * 1 - (1 - 0.8)) / 3   # sphere cap beyond each face
    want = 1.6 ** 3 - (4 / 3 * math.pi - 6 * cap)
    check('box minus sphere watertight', st['watertight'], f"(Euler {st['euler']})")
    check('box minus sphere volume within 3%', abs(st['volume'] / want - 1) < 0.03, f'({st["volume"]:.4f} vs {want:.4f})')
    # 4 blend adds material where shapes meet; morph endpoints equal the inputs
    a, b = move(sphere(0.5), -0.45, 0, 0), move(sphere(0.5), 0.45, 0, 0)
    vh = mesh_stats(*mesh(a | b, 1.2, 64)[:2])['volume']; vb = mesh_stats(*mesh(blend(a, b, 0.3), 1.2, 64)[:2])['volume']
    check('smooth blend volume > hard union volume', vb > vh * 1.02, f'({vb:.4f} vs {vh:.4f})')
    pts = np.random.default_rng(1).uniform(-1, 1, (2000, 3)); c1, c2 = sphere(0.6), box([0.5, 0.5, 0.5])
    check('morph t=0 / t=1 equal the inputs', np.allclose(morph(c1, c2, 0).d(pts), c1.d(pts)) and np.allclose(morph(c1, c2, 1).d(pts), c2.d(pts)))
    # 5 materials survive to the mesh
    s2 = paint(sphere(0.7), 0) | paint(move(box([0.3, 0.3, 0.3]), 0.7, 0, 0), 1)
    V, F, M = mesh(s2, 1.2, 64)
    check('two materials on the mesh', sorted(set(M.tolist())) == [0, 1], f'({np.sum(M == 0)} / {np.sum(M == 1)} faces)')
    # 6 negative control: mismatched tetra split leaves cracks
    V, F, _ = mesh(sphere(1.0), 1.25, 64, split='alternate'); bad = mesh_stats(V, F)
    check('control: alternating tetra split is NOT watertight', not bad['watertight'], f"({bad['open_edges']} open edges)")
    print('selftest:', 'ALL PASSED' if ok else 'FAILED')
    return ok

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('scene', nargs='?'); ap.add_argument('--png'); ap.add_argument('--stl'); ap.add_argument('--obj')
    ap.add_argument('--res', type=int, default=96); ap.add_argument('--size', type=int, default=360)
    ap.add_argument('--set', action='append', default=[]); ap.add_argument('--watch', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest: sys.exit(0 if selftest() else 1)
    if not args.scene: ap.error('scene file required')
    over = {k: float(v) for k, v in (s.split('=', 1) for s in args.set)}
    if not args.watch:
        run_once(args, over); sys.exit(0)
    last = None
    while True:                                   # live coding: re-run on every save
        m = Path(args.scene).stat().st_mtime
        if m != last:
            last = m
            try: run_once(args, over)
            except Exception as e: print(f'error: {e}', flush=True)   # keep the loop alive while typing
        time.sleep(0.2)
