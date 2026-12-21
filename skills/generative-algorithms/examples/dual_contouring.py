#!/usr/bin/env python3
"""Dual contouring: isosurface meshes that keep sharp edges and corners (boxes, CSG cuts, machined shapes).

Marching methods put every vertex on a grid edge, so a box's corner or the crease where two shapes meet
gets cut off or stair-stepped. Dual contouring (Ju, Losasso, Schaefer and Warren 2002) keeps the
connectivity of surface nets (one vertex per crossed cube, one quad per crossed grid edge, see
isosurface_mesh.py) but places each vertex where the surface's tangent planes meet:

  minimise E(x) = sum_i (n_i . (x - p_i))^2      (a quadratic error function, QEF)

over the cube's edge crossings p_i with unit normals n_i (the field's gradient there: "Hermite data").
On a flat patch the planes coincide and the minimum is a whole plane, so solve relative to the mass
point m (the mean of the p_i) with a pseudo-inverse that drops singular values below 0.1, as the paper
does; then x is the point of the minimum set closest to m. Clamp x to its cube (Boris the Brave's
tutorial: the minimiser can leave the cell).

Facts this file checks (Ju et al. 2002; Boris the Brave, 'Dual Contouring Tutorial'; lines marked are
our measurement):
  - corners of a box that do not sit on the grid are found exactly, where surface nets and marching
    tetrahedra miss them by a large part of a cell, provided the corner's cell has a sign change (our
    measurement: a rotated box's tip can poke into a cell without reaching any grid point).
  - the crossings must be the field's true zeros: near a box corner an SDF is not linear along an edge,
    so interpolated crossings are off the surface and take the wrong normal (here: bisection).
  - vertices sit on the surface: max |sdf| over vertices of a box and of a CSG crease.
  - same faces as surface nets, so the mesh is closed with the same Euler characteristic.
  - dropping the singular-value truncation lets vertices on flat faces wander (our measurement).

  python3 dual_contouring.py --out dc.png
  python3 dual_contouring.py --selftest      # 7 checks

Written from those pages; no code copied. Uses dual_faces() and the measures from isosurface_mesh.py.
"""
import argparse
import math
import sys
import time

import numpy as np

import isosurface_mesh as iso


# ---------------------------------------------------------------- fields as f(P), P (..., 3)
def rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def box_sdf(half, c=(0, 0, 0), R=None):
    half, c = np.asarray(half, float), np.asarray(c, float)
    Rt = np.eye(3) if R is None else np.asarray(R).T

    def f(P):
        q = np.abs((P - c) @ Rt.T) - half
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)
    return f


def sphere_sdf(r, c=(0, 0, 0)):
    c = np.asarray(c, float)
    return lambda P: np.linalg.norm(P - c, axis=-1) - r


def cylinder_sdf(r, axis, c=(0, 0, 0)):
    c = np.asarray(c, float)
    keep = [i for i in range(3) if i != axis]
    return lambda P: np.linalg.norm((P - c)[..., keep], axis=-1) - r


def union(a, b):
    return lambda P: np.minimum(a(P), b(P))


def subtract(a, b):
    return lambda P: np.maximum(a(P), -b(P))


def intersect(a, b):
    return lambda P: np.maximum(a(P), b(P))


# ---------------------------------------------------------------- dual contouring
def sample(fn, n, lo=-1.0, hi=1.0):
    t = np.linspace(lo, hi, n)
    P = np.stack(np.meshgrid(t, t, t, indexing="ij"), -1)
    return fn(P), (hi - lo) / (n - 1), lo


def gradient(fn, P, eps=1e-5):
    g = np.stack([(fn(P + d) - fn(P - d)) / (2 * eps) for d in np.eye(3) * eps], -1)
    return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-30)


def dual_contouring(fn, n=49, lo=-1.0, hi=1.0, trunc=0.1, clamp=True, refine=24):
    """Mesh of fn = 0 (inside where fn < 0). Returns (verts, faces)."""
    F, h, lo = sample(fn, n, lo, hi)
    cs = (n - 1,) * 3
    corner = np.stack([F[dx:dx + cs[0], dy:dy + cs[1], dz:dz + cs[2]] for dx, dy, dz in iso.CORNERS], -1)
    inside = corner < 0
    active = inside.any(-1) & ~inside.all(-1)
    ci = np.argwhere(active)
    C = corner[active]                                     # (A, 8)
    pts = np.zeros((len(ci), 12, 3))
    msk = np.zeros((len(ci), 12), bool)
    for e, (a, b) in enumerate(iso.CUBE_EDGES):
        va, vb = C[:, a], C[:, b]
        cross = (va < 0) != (vb < 0)
        t = np.where(cross, va / np.where(cross, va - vb, 1.0), 0.0)
        pa, pb = iso.CORNERS[a].astype(float), iso.CORNERS[b].astype(float)
        pts[:, e] = pa + t[:, None] * (pb - pa)
        msk[:, e] = cross
    if refine:
        # the true crossing, by bisection on fn along each crossed edge: near a box's corner the field is not
        # linear along an edge, and an interpolated point there is off the surface with the wrong normal
        lo_t = np.zeros(msk.shape)
        hi_t = np.ones(msk.shape)
        A = np.zeros(pts.shape)
        B = np.zeros(pts.shape)
        for e, (a, b) in enumerate(iso.CUBE_EDGES):
            A[:, e], B[:, e] = iso.CORNERS[a], iso.CORNERS[b]
        fa_in = (np.take(C, [a for a, _ in iso.CUBE_EDGES], axis=1) < 0)
        for _ in range(refine):
            mid = 0.5 * (lo_t + hi_t)
            fm = fn((ci[:, None, :] + A + mid[..., None] * (B - A)) * h + lo)
            same = (fm < 0) == fa_in
            lo_t = np.where(same, mid, lo_t)
            hi_t = np.where(same, hi_t, mid)
        tt = 0.5 * (lo_t + hi_t)
        pts = np.where(msk[..., None], A + tt[..., None] * (B - A), pts)
    world = (ci[:, None, :] + pts) * h + lo
    nrm = gradient(fn, world) * msk[..., None]             # unit normals, zero rows where no crossing
    mass = (pts * msk[..., None]).sum(1) / msk.sum(1, keepdims=True)
    b = np.einsum("aij,aij->ai", nrm, pts - mass[:, None, :])
    U, S, Vt = np.linalg.svd(nrm, full_matrices=False)    # (A,12,3), (A,3), (A,3,3)
    Sinv = np.where(S > trunc, 1.0 / np.where(S > 0, S, 1.0), 0.0)
    x = mass + np.einsum("aji,aj,akj,ak->ai", Vt, Sinv, U, b)
    if clamp:
        x = np.clip(x, 0.0, 1.0)
    verts = (ci + x) * h + lo
    cell_id = -np.ones(cs, int)
    cell_id[active] = np.arange(len(ci))
    return verts, iso.dual_faces(F, cell_id)


def mt_mesh(fn, n=49, lo=-1.0, hi=1.0):
    F, h, lo = sample(fn, n, lo, hi)
    return iso.marching_tetrahedra(F, 0.0, h, lo)


def sn_mesh(fn, n=49, lo=-1.0, hi=1.0):
    F, h, lo = sample(fn, n, lo, hi)
    return iso.surface_nets(F, 0.0, h, lo)


def box_corners(half, c=(0, 0, 0), R=None):
    s = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)
    Rm = np.eye(3) if R is None else np.asarray(R)
    return (s * half) @ Rm.T + np.asarray(c, float)


def corner_miss(v, corners):
    return np.array([np.linalg.norm(v - k, axis=1).min() for k in corners])


# ---------------------------------------------------------------- self-test
def selftest():
    ok = total = 0

    def check(cond, msg):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        print(("PASS " if cond else "FAIL ") + msg)

    n = 49
    h = 2.0 / (n - 1)
    half, cen = np.array([0.53, 0.41, 0.37]), np.array([0.031, -0.017, 0.012])
    R = rot(0.35, -0.5, 0.6)
    for label, Rm in (("axis-aligned", None), ("rotated", R)):
        fn = box_sdf(half, cen, Rm)
        ks = box_corners(half, cen, Rm)
        res = {}
        for name, mk in (("DC", dual_contouring), ("SN", sn_mesh), ("MT", mt_mesh)):
            v, f = mk(fn, n)
            miss = corner_miss(v, ks) / h
            res[name] = (miss, np.abs(fn(v)) / h, iso.volume(v, f) / (8 * half.prod()) - 1, iso.topology(v, f))
        exact = {k: int((r[0] < 1e-3).sum()) for k, r in res.items()}
        if label == "axis-aligned":
            check(exact["DC"] == 8 and exact["SN"] == 0 and exact["MT"] == 0 and res["DC"][3][:2] == (2, True)
                  and abs(res["DC"][2]) < 1e-5,
                  f"axis-aligned box off the grid ({n}^3): DC finds all 8 corners (worst {res['DC'][0].max():.1e} cells); "
                  f"surface nets misses by up to {res['SN'][0].max():.2f} cells, marching tetrahedra {res['MT'][0].max():.2f}; "
                  f"volume error DC {100 * res['DC'][2]:+.4f}%, SN {100 * res['SN'][2]:+.2f}%, MT {100 * res['MT'][2]:+.2f}%; "
                  "closed, chi 2")
        else:
            F, _, _ = sample(fn, n)
            silent = 0
            for k in ks:
                c = np.floor((k + 1.0) / h).astype(int)
                vals = np.array([F[tuple(c + o)] for o in iso.CORNERS])
                silent += int(not (vals < 0).any())
            on_dc = (res["DC"][1] < 1e-3).mean()
            on_sn = (res["SN"][1] < 1e-3).mean()
            check(exact["DC"] >= 4 and exact["SN"] == 0 and on_dc > on_sn and res["DC"][3][0] == 2
                  and res["DC"][3] == res["SN"][3],
                  f"rotated box: DC finds {exact['DC']} of 8 corners exactly; {silent} of the misses sit in cells with no "
                  f"sign change at all (the tip pokes into a cell without reaching a grid point), which a method reading only "
                  f"the grid samples cannot see; {100 * on_dc:.1f}% of DC vertices are within 1e-3 cells of the surface vs {100 * on_sn:.1f}% for "
                  f"surface nets; volume error DC {100 * res['DC'][2]:+.3f}%, SN {100 * res['SN'][2]:+.2f}%, MT "
                  f"{100 * res['MT'][2]:+.2f}%; chi 2, with {res['DC'][3][2]} non-manifold edges, "
                  f"the same as surface nets (marching tetrahedra: {res['MT'][3][2]})")

    # CSG crease: box minus a sphere, plus a cylinder bore
    shape = subtract(subtract(box_sdf([0.6, 0.6, 0.6]), sphere_sdf(0.72, (0.45, 0.45, 0.45))), cylinder_sdf(0.22, 2))
    v, f_csg = dual_contouring(shape, n)
    vs, fs = sn_mesh(shape, n)
    f = f_csg
    d_dc, d_sn = np.abs(shape(v)) / h, np.abs(shape(vs)) / h
    chi, closed, nm = iso.topology(v, f)
    check(np.percentile(d_dc, 99) < np.percentile(d_sn, 99) / 5 and d_dc.max() < d_sn.max() / 5 and chi == 0 and nm <= 4,
          f"CSG (cube minus a sphere, bored through): 99th percentile vertex distance to the surface DC "
          f"{np.percentile(d_dc, 99):.3f} cells, max {d_dc.max():.3f}; surface nets {np.percentile(d_sn, 99):.3f}, max "
          f"{d_sn.max():.3f}; chi {chi} (one hole: genus 1), but {nm} non-manifold edges: dual contouring inherits surface nets' connectivity, thin spots included")

    # smooth shape: no worse than the others
    fn = sphere_sdf(0.8)
    out = {}
    for name, mk in (("DC", dual_contouring), ("SN", sn_mesh), ("MT", mt_mesh)):
        v, f = mk(fn, 33)
        out[name] = (iso.area(v, f) / (4 * math.pi * 0.64) - 1, iso.volume(v, f) / (4 / 3 * math.pi * 0.512) - 1)
    check(abs(out["DC"][1]) < abs(out["SN"][1]) and abs(out["DC"][1]) < 0.01,
          "smooth sphere at 33^3: volume error DC {:+.3f}%, surface nets {:+.3f}%, marching tetrahedra {:+.3f}%; area "
          "{:+.2f}% / {:+.2f}% / {:+.2f}%".format(*(100 * out[k][1] for k in ("DC", "SN", "MT")),
                                                  *(100 * out[k][0] for k in ("DC", "SN", "MT"))))

    # same connectivity as surface nets
    F, hh, lo = sample(shape, n)
    vs2, fs2 = iso.surface_nets(F, 0.0, hh, lo)
    check(np.array_equal(f_csg, fs2),
          f"faces identical to surface nets on the CSG shape ({len(f_csg)} triangles): only the vertex positions differ")

    # truncation: without it, flat faces with finite-difference normals let vertices wander inside the cell
    fn = box_sdf(half, cen, R)
    v0, _ = dual_contouring(fn, n, trunc=1e-12, clamp=False)
    v1, _ = dual_contouring(fn, n, trunc=0.1, clamp=False)
    F, hh, lo = sample(fn, n)
    vs, _ = iso.surface_nets(F, 0.0, hh, lo)
    w0, w1 = np.abs(fn(v0)).max() / h, np.abs(fn(v1)).max() / h
    s0 = np.linalg.norm(v0 - vs, axis=1).max() / h
    s1 = np.linalg.norm(v1 - vs, axis=1).max() / h
    check(s1 <= s0 and w1 < 1e-3,
          f"singular values below 0.1 dropped: vertices move at most {s1:.2f} cells from the mass point and sit "
          f"{w1:.1e} off the surface; with no truncation and no clamp they move up to {s0:.2f} cells ({w0:.1e} off)")

    t0 = time.time()
    dual_contouring(shape, 97)
    dt = time.time() - t0
    check(dt < 30, f"CSG shape at 97^3 in {dt:.1f} s (NumPy, batched 3x3 SVDs)")
    print(f"{ok}/{total} checks passed")
    return ok == total


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="dual_contouring.png")
    ap.add_argument("--n", type=int, default=41)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    R = rot(0.3, -0.45, 0.5)
    shape = subtract(subtract(box_sdf([0.42, 0.42, 0.42], R=R), sphere_sdf(0.5, np.array([0.32, 0.32, 0.32]) @ R.T)),
                     cylinder_sdf(0.15, 2))
    shape = union(shape, sphere_sdf(0.16, np.array([-0.42, -0.42, 0.42]) @ R.T))
    meshes = [("marching tetrahedra", *mt_mesh(shape, a.n)), ("surface nets", *sn_mesh(shape, a.n)),
              ("dual contouring", *dual_contouring(shape, a.n))]
    iso.render(a.out, [(f"{name} ({len(f)} tris)", v, f, col) for (name, v, f), col in
                       zip(meshes, [(0.80, 0.55, 0.40), (0.45, 0.62, 0.78), (0.86, 0.72, 0.38)])],
               light=(-0.2, -0.75, 0.65))
    import json
    print(json.dumps({name: int(len(f)) for name, v, f in meshes}))


if __name__ == "__main__":
    main()
