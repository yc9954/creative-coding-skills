#!/usr/bin/env python3
"""Check and preview an ASCII STL without any CAD software.
- triangle count, welded vertex count, bounding box
- manifold / watertight test: every undirected edge used by exactly 2 triangles, and every directed
  edge exactly once (consistent orientation); reports open and over-shared edges
- volume by the divergence theorem (signed tetrahedra) and Euler characteristic V - E + F
- closure residual |sum of face vector areas| / total area: 0 for any closed surface, and it stays ~0
  when CSG booleans leave T-junctions or slivers (vertex on a neighbour's edge) that break the strict test
- flat-shaded PNG preview (painter's algorithm, 2x supersampling)
Usage: stl_tool.py model.stl --png preview.png [--expect-volume V --tol 1e-6] [--allow-tjunctions]"""
import argparse
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw


def load_ascii_stl(path):
    v = [list(map(float, ln.split()[1:4])) for ln in open(path) if ln.strip().startswith('vertex')]
    return np.array(v).reshape(-1, 3, 3)


def analyse(tris, weld=1e-6):
    pts = tris.reshape(-1, 3)
    keys = np.round(pts / weld).astype(np.int64)
    _, idx = np.unique(keys, axis=0, return_inverse=True)
    F = idx.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]   # drop degenerate
    directed = Counter()
    for a, b, c in F:
        directed[(a, b)] += 1; directed[(b, c)] += 1; directed[(c, a)] += 1
    undirected = Counter()
    for (a, b), n in directed.items():
        undirected[(min(a, b), max(a, b))] += n
    open_e = sum(1 for n in undirected.values() if n == 1)
    multi = sum(1 for n in undirected.values() if n > 2)
    flipped = sum(1 for (a, b), n in directed.items() if n > 1 or directed.get((b, a), 0) != 1)
    vol = np.einsum('ij,ij->i', tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6.0
    av = 0.5 * np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    closure = np.linalg.norm(av.sum(0)) / np.linalg.norm(av, axis=1).sum()
    V = len(np.unique(F)); E = len(undirected)
    return dict(triangles=len(tris), vertices=V, edges=E, open_edges=open_e, multi_edges=multi,
                bad_orientation=flipped, volume=vol, closure=closure, area=np.linalg.norm(av, axis=1).sum(), euler=V - E + len(F),
                watertight=open_e == 0 and multi == 0 and flipped == 0,
                bbox=(pts.min(0), pts.max(0)))


def render(tris, out, elev=25, azim=35, size=900, color=(232, 120, 80), bg=(246, 243, 236)):
    S = 2
    c = (tris.reshape(-1, 3).min(0) + tris.reshape(-1, 3).max(0)) / 2
    t = tris - c
    a, e = np.radians(azim), np.radians(elev)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    # camera looks along +y after rotation; z is up on screen
    t = t @ Rz.T
    t = t @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T     # z-up model -> y-up view
    t = t @ Rx.T
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    # smooth facet noise (non-planar quads split in two) but keep creases: average each normal with
    # edge-neighbours that are within ~25 degrees
    pts = tris.reshape(-1, 3)
    _, idx = np.unique(np.round(pts / 1e-6).astype(np.int64), axis=0, return_inverse=True)
    F = idx.reshape(-1, 3)
    edge_faces = {}
    for k, f in enumerate(F):
        for i in range(3):
            edge_faces.setdefault((min(f[i], f[(i + 1) % 3]), max(f[i], f[(i + 1) % 3])), []).append(k)
    ns = n.copy()
    for faces in edge_faces.values():
        if len(faces) == 2:
            a, b = faces
            if n[a] @ n[b] > 0.9:
                ns[a] += n[b]; ns[b] += n[a]
    n = ns / (np.linalg.norm(ns, axis=1, keepdims=True) + 1e-12)
    light = np.array([-0.4, 0.6, 0.7]); light /= np.linalg.norm(light)
    shade = 0.28 + 0.72 * np.clip(n @ light, 0, 1)
    scale = 0.8 * size * S / (np.ptp(t[..., :2].reshape(-1, 2), axis=0).max() + 1e-9)
    im = Image.new('RGB', (size * S, size * S), bg)
    d = ImageDraw.Draw(im)
    order = np.argsort(t[..., 2].mean(1))                     # far (small z) first
    for k in order:
        if n[k, 2] <= 0:                                      # back-face cull (camera at +z)
            continue
        poly = [(size * S / 2 + p[0] * scale, size * S / 2 - p[1] * scale) for p in t[k]]
        col = tuple(int(ch * shade[k]) for ch in color)
        d.polygon(poly, fill=col, outline=col)
    im.resize((size, size), Image.LANCZOS).save(out)


def report(name, tris):
    r = analyse(tris)
    lo, hi = r['bbox']
    print(f"{name}: {r['triangles']} triangles, V={r['vertices']} E={r['edges']} Euler={r['euler']}")
    print(f"  bbox {np.round(lo, 3)} .. {np.round(hi, 3)}, volume {r['volume']:.4f}")
    print(f"  open edges {r['open_edges']}, edges shared by >2 faces {r['multi_edges']}, "
          f"orientation errors {r['bad_orientation']} -> watertight manifold: {r['watertight']}")
    print(f"  surface area {r['area']:.2f}, closure residual {r['closure']:.2e}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stl')
    ap.add_argument('--png')
    ap.add_argument('--expect-volume', type=float)
    ap.add_argument('--tol', type=float, default=1e-6)
    ap.add_argument('--elev', type=float, default=25)
    ap.add_argument('--azim', type=float, default=35)
    ap.add_argument('--allow-tjunctions', action='store_true',
                    help='pass on closure residual < 1e-6 even if the strict edge test fails')
    a = ap.parse_args()
    tris = load_ascii_stl(a.stl)
    r = report(a.stl, tris)
    closed = r['watertight'] or (a.allow_tjunctions and r['closure'] < 1e-6)
    ok = closed and r['volume'] > 0
    if a.expect_volume is not None:
        rel = abs(r['volume'] - a.expect_volume) / abs(a.expect_volume)
        print(f"  volume vs expected {a.expect_volume:.4f}: rel err {rel:.2e} (tol {a.tol:g})")
        ok = ok and rel <= a.tol
    if a.png:
        render(tris, a.png, a.elev, a.azim)
        print('  preview ->', a.png)
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
