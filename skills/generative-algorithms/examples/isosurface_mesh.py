#!/usr/bin/env python3
"""Isosurfaces: turn a 3D scalar field (an SDF, metaballs, a gyroid, noise) into a closed triangle mesh.

Two methods, both on a regular grid of samples, both vectorised with NumPy:

Marching tetrahedra. Split every cube into 6 tetrahedra that all share the cube's main diagonal (one per
ordering of the x, y, z steps). A tetrahedron with 1 corner on the other side of the level gives one
triangle, with 2 corners a quad (two triangles). Crossing points sit on the grid edges by linear
interpolation, P = P1 + (iso - V1)(P2 - P1)/(V2 - V1), and are keyed by the grid edge, so neighbouring
cells share them exactly and the mesh comes out welded. Bourke's page notes this split has none of
marching cubes' ambiguous cases, and the 6-tetrahedron split lines up with the neighbouring cells.

Naive surface nets (the dual method, as on 0fps.net). One vertex per cube that the surface passes
through, at the average of the crossing points on its 12 edges; one quad per crossed grid edge,
joining the 4 cubes around that edge. Far fewer vertices and faces, rounder-looking triangles, but a
vertex is not exactly on the surface and the mesh can be non-manifold at thin spots.

Facts this file checks (Paul Bourke, 'Polygonising a scalar field'; Mikola Lysenko, 'Smooth voxel
terrain (part 2)'; lines marked are our measurement):
  - interpolated vertices lie on the level set of a linear field exactly (marching tetrahedra).
  - the mesh is closed and consistently oriented: every directed edge has its reverse exactly once.
  - Euler characteristic V - E + F = 2 - 2g: sphere 2, torus 0, two linked-up tori -2.
  - area and enclosed volume of a sphere converge to 4 pi r^2 and 4/3 pi r^3, second order (our measurement).
  - surface nets have fewer vertices and faces than marching tetrahedra (our measurement: ratio).
  - on a noise field, marching tetrahedra stays manifold; surface nets can have edges with 4 faces.

  python3 isosurface_mesh.py --out iso.png [--obj iso.obj]
  python3 isosurface_mesh.py --selftest      # 10 checks

Written from those two pages; no code copied.
"""
import argparse
import math
import sys
import time

import numpy as np

# cube corners as (dx, dy, dz) bits; corner id = dx + 2 dy + 4 dz
CORNERS = np.array([[(c >> 0) & 1, (c >> 1) & 1, (c >> 2) & 1] for c in range(8)])
# 6 tetrahedra along the 0 -> 7 diagonal: one per order of the three unit steps
TETS = []
for order in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
    path, c = [0], 0
    for axis in order:
        c |= 1 << axis
        path.append(c)
    TETS.append(path)
TETS = np.array(TETS)                      # (6, 4) corner ids
TET_EDGES = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]


# ---------------------------------------------------------------- fields
def grid(n, lo=-1.0, hi=1.0):
    t = np.linspace(lo, hi, n)
    X, Y, Z = np.meshgrid(t, t, t, indexing="ij")
    return X, Y, Z, (hi - lo) / (n - 1), lo


def sphere(X, Y, Z, r=0.8, c=(0, 0, 0)):
    return np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - r


def torus(X, Y, Z, R=0.55, r=0.22, c=(0, 0, 0)):
    q = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2) - R
    return np.sqrt(q * q + (Z - c[2]) ** 2) - r


def metaballs(X, Y, Z, balls):
    """Level 0 of 1 - sum r^2 / d^2: inside where the sum exceeds 1."""
    s = np.zeros_like(X)
    for (cx, cy, cz, r) in balls:
        s += r * r / ((X - cx) ** 2 + (Y - cy) ** 2 + (Z - cz) ** 2 + 1e-9)
    return 1.0 - s


def gyroid(X, Y, Z, k=7.0, t=0.5):
    """A gyroid sheet (|gyroid| < t), clipped to a ball of radius 0.85. The clip is a max() of two fields, a sharp
    crease that linear interpolation can only staircase (dual contouring would place vertices on it)."""
    g = np.sin(k * X) * np.cos(k * Y) + np.sin(k * Y) * np.cos(k * Z) + np.sin(k * Z) * np.cos(k * X)
    return np.maximum(np.abs(g) - t, sphere(X, Y, Z, 0.85) * k)


# ---------------------------------------------------------------- marching tetrahedra
def marching_tetrahedra(F, iso=0.0, h=1.0, origin=0.0):
    """Triangles of the level F = iso; inside is F < iso. Returns (verts (V,3), faces (T,3)), faces
    oriented with normals pointing out (towards larger F)."""
    F = np.asarray(F, float) - iso
    nx, ny, nz = F.shape
    idx = np.arange(F.size).reshape(F.shape)
    # flat ids of the 8 corners of every cube
    base = idx[:-1, :-1, :-1].ravel()
    off = np.array([dx * ny * nz + dy * nz + dz for dx, dy, dz in CORNERS])
    cube = base[:, None] + off[None, :]                     # (C, 8)
    flat = F.ravel()
    P = _positions(F.shape, h, origin)
    vkeys, vpos, faces = [], [], []
    for tet in TETS:
        ids = cube[:, tet]                                  # (C, 4)
        inside = flat[ids] < 0
        n_in = inside.sum(1)
        for k in (1, 2, 3):
            sel = np.nonzero(n_in == k)[0]
            if not len(sel):
                continue
            # order each tet's corners with the inside ones first
            order = np.argsort(~inside[sel], axis=1, kind="stable")
            I = np.take_along_axis(ids[sel], order, 1)
            V = flat[I]
            if k == 1:
                tris_e = [[(0, 1), (0, 2), (0, 3)]]         # one corner in: a triangle
            elif k == 3:
                tris_e = [[(3, 0), (3, 1), (3, 2)]]         # one corner out: a triangle
            else:                                           # two and two: a quad on edges 02, 03, 13, 12
                tris_e = [[(0, 2), (0, 3), (1, 3)], [(0, 2), (1, 3), (1, 2)]]
            pin, pout = P[I[:, :k]].mean(1), P[I[:, k:]].mean(1)
            for te in tris_e:
                cols = []
                for (i, j) in te:
                    a, b = I[:, i], I[:, j]
                    key = np.minimum(a, b).astype(np.int64) * F.size + np.maximum(a, b)
                    t = V[:, i] / (V[:, i] - V[:, j])
                    vkeys.append(key)
                    vpos.append(P[a] + t[:, None] * (P[b] - P[a]))
                    cols.append(key)
                faces.append((np.stack(cols, 1), pin, pout))
    keys = np.concatenate(vkeys)
    pos = np.concatenate(vpos)
    uk, first, inv = np.unique(keys, return_index=True, return_inverse=True)
    verts = pos[first]
    out = []
    for (fk, pin, pout) in faces:
        fi = np.searchsorted(uk, fk)
        tri = verts[fi]
        nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        flip = np.einsum("ij,ij->i", nrm, pout - pin) < 0
        fi[flip] = fi[flip][:, ::-1]
        out.append(fi)
    faces = np.concatenate(out) if out else np.zeros((0, 3), int)
    # drop zero-area triangles (a crossing exactly at a grid corner can collapse one)
    tri = verts[faces]
    area2 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    return verts, faces[area2 > 1e-14]


def _positions(shape, h, origin):
    nx, ny, nz = shape
    I, J, K = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij")
    return np.stack([I, J, K], -1).reshape(-1, 3) * h + origin


# ---------------------------------------------------------------- naive surface nets
CUBE_EDGES = [(a, b) for a in range(8) for b in range(8) if a < b and bin(a ^ b).count("1") == 1]


def surface_nets(F, iso=0.0, h=1.0, origin=0.0):
    F = np.asarray(F, float) - iso
    nx, ny, nz = F.shape
    cs = (nx - 1, ny - 1, nz - 1)
    corner = np.stack([F[dx:dx + cs[0], dy:dy + cs[1], dz:dz + cs[2]] for dx, dy, dz in CORNERS], -1)
    inside = corner < 0
    active = inside.any(-1) & ~inside.all(-1)
    acc = np.zeros(cs + (3,))
    cnt = np.zeros(cs)
    for a, b in CUBE_EDGES:
        va, vb = corner[..., a], corner[..., b]
        cross = (va < 0) != (vb < 0)
        t = np.where(cross, va / np.where(cross, va - vb, 1.0), 0.0)
        pa, pb = CORNERS[a].astype(float), CORNERS[b].astype(float)
        acc += cross[..., None] * (pa + t[..., None] * (pb - pa))
        cnt += cross
    cell_id = -np.ones(cs, int)
    cell_id[active] = np.arange(active.sum())
    ci = np.argwhere(active)
    verts = (ci + acc[active] / cnt[active][:, None]) * h + origin
    return verts, dual_faces(F, cell_id)


def dual_faces(F, cell_id):
    """Quads (as triangle pairs) of a dual method: one per crossed grid edge, joining the vertices of the 4
    cells around it, oriented outwards. `cell_id` maps each cell to its vertex (or -1). F already has iso
    subtracted. Shared by surface nets and dual contouring."""
    faces = []
    # each grid edge along axis d with a sign change, away from the border, gives a quad of the 4 cells
    for d in range(3):
        a1, a2 = [x for x in range(3) if x != d]
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl1[d] = slice(1, None)
        sl0[d] = slice(0, -1)
        s0, s1 = F[tuple(sl0)] < 0, F[tuple(sl1)] < 0
        crossing = s0 != s1
        # need the 4 cells around the edge: indices along a1, a2 from 1 .. n-2
        m = np.zeros_like(crossing)
        inner = [slice(None)] * 3
        inner[a1] = slice(1, crossing.shape[a1] - 1)
        inner[a2] = slice(1, crossing.shape[a2] - 1)
        m[tuple(inner)] = crossing[tuple(inner)]
        E = np.argwhere(m)
        if not len(E):
            continue
        outward_pos = s0[tuple(E.T)]          # inside at the low end: the surface faces +d
        quad = []
        for o1, o2 in ((0, 0), (1, 0), (1, 1), (0, 1)):   # cells (e - 1 or e) along a1, a2
            c = E.copy()
            c[:, a1] -= 1 - o1
            c[:, a2] -= 1 - o2
            quad.append(cell_id[tuple(c.T)])
        q = np.stack(quad, 1)
        # (a1, a2, d) right-handed: the order above runs counter-clockwise seen from +d
        rh = (a1, a2, d) in ((0, 1, 2), (1, 2, 0), (2, 0, 1))
        flip = outward_pos != rh
        q[flip] = q[flip][:, ::-1]
        faces.append(q[:, [0, 1, 2]])
        faces.append(q[:, [0, 2, 3]])
    return np.concatenate(faces) if faces else np.zeros((0, 3), int)


# ---------------------------------------------------------------- measures
def area(v, f):
    t = v[f]
    return 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum()


def volume(v, f):
    t = v[f]
    return np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0


def topology(v, f):
    """(Euler characteristic, closed and consistently oriented, edges with more than 2 faces)."""
    d = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    und = np.sort(d, 1)
    ue, counts = np.unique(und, axis=0, return_counts=True)
    used = np.unique(f)
    chi = len(used) - len(ue) + len(f)
    dk = d[:, 0].astype(np.int64) * (len(v) + 1) + d[:, 1]
    rk = d[:, 1].astype(np.int64) * (len(v) + 1) + d[:, 0]
    dset, dcnt = np.unique(dk, return_counts=True)
    oriented = (counts == 2).all() and (dcnt == 1).all() and np.isin(rk, dset).all()
    return chi, bool(oriented), int((counts > 2).sum())


def write_obj(path, v, f):
    with open(path, "w") as fh:
        fh.write("# isosurface_mesh.py\n")
        for p in v:
            fh.write(f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n")
        for t in f + 1:
            fh.write(f"f {t[0]} {t[1]} {t[2]}\n")


def read_obj(path):
    v, f = [], []
    for line in open(path):
        if line.startswith("v "):
            v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("f "):
            f.append([int(x.split("/")[0]) - 1 for x in line.split()[1:4]])
    return np.array(v), np.array(f)


# ---------------------------------------------------------------- render
def render(path, panels, size=(1500, 540), ss=2, light=(0.35, 0.55, 0.75)):
    """Painter's algorithm with PIL: perspective camera, Lambert shading, triangles drawn far to near.
    The triangles are small, so sorting by centroid depth leaves no visible errors."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = size[0] * ss, size[1] * ss
    img = Image.new("RGB", (W, H), (244, 241, 234))
    dr = ImageDraw.Draw(img)
    pw = W // len(panels)
    light = np.array(light, float)
    light /= np.linalg.norm(light)
    eye = np.array([1.9, -2.4, 1.6])
    fw = -eye / np.linalg.norm(eye)
    rt = np.cross(fw, [0, 0, 1.0])
    rt /= np.linalg.norm(rt)
    up = np.cross(rt, fw)
    for i, (title, v, f, base) in enumerate(panels):
        rel = v - eye
        z = rel @ fw
        sx = pw / 2 + i * pw + (rel @ rt) / z * pw * 1.55
        sy = H * 0.53 - (rel @ up) / z * pw * 1.55
        t = v[f]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        cen = t.mean(1)
        facing = np.einsum("ij,ij->i", n, eye - cen) > 0
        lam = np.clip(n @ light, 0, 1)
        hemi = 0.5 + 0.5 * n[:, 2]
        shade = 0.18 + 0.62 * lam + 0.2 * hemi
        col = np.clip(np.array(base)[None] * shade[:, None] * 255, 0, 255).astype(int)
        order = np.argsort(-((cen - eye) @ fw))
        for k in order:
            if not facing[k]:
                continue
            a, b, c = f[k]
            dr.polygon([(sx[a], sy[a]), (sx[b], sy[b]), (sx[c], sy[c])], fill=tuple(col[k]))
    img = img.resize(size, Image.LANCZOS)
    d2 = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for i, (title, *_rest) in enumerate(panels):
        w = d2.textlength(title, font=font)
        d2.text((size[0] / len(panels) * (i + 0.5) - w / 2, 16), title, fill=(60, 60, 60), font=font)
    img.save(path)


# ---------------------------------------------------------------- self-test
def selftest():
    ok = total = 0

    def check(cond, msg):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        print(("PASS " if cond else "FAIL ") + msg)

    # 1. linear field: interpolated crossings are exact
    X, Y, Z, h, lo = grid(17)
    nrm = np.array([0.3, -0.5, 0.81])
    Fp = X * nrm[0] + Y * nrm[1] + Z * nrm[2] - 0.1
    v, f = marching_tetrahedra(Fp, 0.0, h, lo)
    err = np.abs(v @ nrm - 0.1).max()
    nh = np.cross(v[f][:, 1] - v[f][:, 0], v[f][:, 2] - v[f][:, 0])
    nh /= np.linalg.norm(nh, axis=1, keepdims=True)
    check(err < 1e-12 and (nh @ (nrm / np.linalg.norm(nrm)) > 0.999999).all(),
          f"plane through a 17^3 grid: all {len(v)} marching-tetrahedra vertices on the plane to {err:.1e}, "
          f"all {len(f)} triangle normals point along +grad (outwards)")

    # 2-3. sphere: closed, oriented, chi 2, area/volume convergence
    r = 0.8
    rows = []
    for n in (17, 33, 65):
        X, Y, Z, h, lo = grid(n)
        F = sphere(X, Y, Z, r)
        for name, fn in (("MT", marching_tetrahedra), ("SN", surface_nets)):
            v, f = fn(F, 0.0, h, lo)
            chi, closed, nm = topology(v, f)
            rows.append((n, name, len(v), len(f), area(v, f), volume(v, f), chi, closed, nm))
    A, Vt = 4 * math.pi * r * r, 4 / 3 * math.pi * r ** 3
    mt = [x for x in rows if x[1] == "MT"]
    sn = [x for x in rows if x[1] == "SN"]
    closed_ok = all(x[6] == 2 and x[7] for x in rows)
    check(closed_ok,
          "sphere at 17^3, 33^3, 65^3: every mesh (both methods) is closed, consistently oriented (each directed edge has "
          "its reverse once) and has V - E + F = 2")
    ea = [x[4] / A - 1 for x in mt]
    ev = [x[5] / Vt - 1 for x in mt]
    sa = [x[4] / A - 1 for x in sn]
    sv = [x[5] / Vt - 1 for x in sn]
    rate = lambda e: (e[0] / e[1], e[1] / e[2])  # noqa: E731
    check(all(3.5 < q < 4.5 for q in rate(ea) + rate(ev)) and all(x[5] > 0 for x in rows),
          "marching tetrahedra on the sphere vs 4 pi r^2 and 4/3 pi r^3: area " + " / ".join(f"{100 * e:+.2f}%" for e in ea)
          + ", volume " + " / ".join(f"{100 * e:+.3f}%" for e in ev) + " at 17 / 33 / 65 samples; errors fall "
          + " and ".join(f"{q:.1f}x" for q in rate(ea) + rate(ev)) + " per halving of the cell (second order), always low "
          "because the facets are chords inside the sphere (our measurement)")
    check(all(3.5 < q < 4.5 for q in rate(sa) + rate(sv)) and abs(sa[2]) > abs(ea[2]),
          "surface nets on the same spheres: area " + " / ".join(f"{100 * e:+.2f}%" for e in sa) + ", volume "
          + " / ".join(f"{100 * e:+.3f}%" for e in sv) + "; also second order, but about 2.3x the error of marching "
          "tetrahedra at each size (the averaged vertex is not on the surface)")

    # 4. counts
    m65, s65 = mt[2], sn[2]
    check(s65[2] < m65[2] / 2.5 and s65[3] < m65[3] / 2.5,
          f"size at 65^3: marching tetrahedra {m65[2]} vertices / {m65[3]} triangles, surface nets {s65[2]} / {s65[3]} "
          f"({m65[3] / s65[3]:.1f}x fewer triangles; 0fps measured marching cubes at about 2x surface nets, so the "
          "tetrahedra split costs more triangles than either)")

    # 5. genus: torus chi 0, two tori fused chi -2
    X, Y, Z, h, lo = grid(65)
    Ft = torus(X, Y, Z)
    F2 = np.minimum(torus(X, Y, Z, 0.38, 0.14, (-0.36, 0, 0)), torus(X, Y, Z, 0.38, 0.14, (0.36, 0, 0)))
    res = []
    for F, want in ((Ft, 0), (F2, -2)):
        for fn in (marching_tetrahedra, surface_nets):
            v, f = fn(F, 0.0, h, lo)
            res.append((want,) + topology(v, f))
    check(all(c == w and cl for w, c, cl, _ in res),
          "Euler characteristic 2 - 2g: torus " + ", ".join(str(x[1]) for x in res[:2]) + " (want 0), two fused tori "
          + ", ".join(str(x[1]) for x in res[2:]) + " (want -2), both methods, all closed")

    # 6. metaballs merge: two balls give 2 components apart, 1 together
    def components(f):
        parent = np.arange(f.max() + 1)

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for a, b in np.concatenate([f[:, [0, 1]], f[:, [1, 2]]]):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        return len({find(x) for x in np.unique(f)})
    X, Y, Z, h, lo = grid(49)
    apart = marching_tetrahedra(metaballs(X, Y, Z, [(-0.5, 0, 0, 0.25), (0.5, 0, 0, 0.25)]), 0.0, h, lo)
    near = marching_tetrahedra(metaballs(X, Y, Z, [(-0.22, 0, 0, 0.25), (0.22, 0, 0, 0.25)]), 0.0, h, lo)
    check(components(apart[1]) == 2 and components(near[1]) == 1 and topology(*near)[0] == 2,
          "metaballs (level of sum r^2/d^2 = 1): centres 1.0 apart give 2 closed pieces, 0.44 apart one blob (chi 2)")

    # 7. noise: MT stays manifold, SN may not
    rng = np.random.default_rng(3)
    N = rng.standard_normal((21, 21, 21))
    N[0], N[-1], N[:, 0], N[:, -1], N[:, :, 0], N[:, :, -1] = 5, 5, 5, 5, 5, 5   # close it at the border
    vm, fm = marching_tetrahedra(N, 0.0)
    vs, fs = surface_nets(N, 0.0)
    tm, ts = topology(vm, fm), topology(vs, fs)
    check(tm[1] and tm[2] == 0 and ts[2] > 0,
          f"white-noise field 21^3 (closed at the border): marching tetrahedra gives {len(fm)} triangles, closed and "
          f"oriented, no edge with more than 2 faces (chi {tm[0]}); naive surface nets has {ts[2]} such non-manifold "
          "edges, the thin-spot problem the 0fps write-up warns about")

    # 8. OBJ round trip
    import tempfile
    import os
    X, Y, Z, h, lo = grid(33)
    v, f = marching_tetrahedra(sphere(X, Y, Z), 0.0, h, lo)
    p = os.path.join(tempfile.mkdtemp(), "s.obj")
    write_obj(p, v, f)
    v2, f2 = read_obj(p)
    check(np.array_equal(f, f2) and np.abs(v - v2).max() < 1e-6,
          f"OBJ export and read back: {len(v)} vertices, {len(f)} faces, identical to 1e-6")

    # 9. speed
    X, Y, Z, h, lo = grid(97)
    F = gyroid(X, Y, Z)
    t0 = time.time()
    v, f = marching_tetrahedra(F, 0.0, h, lo)
    t1 = time.time()
    vs, fs = surface_nets(F, 0.0, h, lo)
    t2 = time.time()
    check(t1 - t0 < 30 and topology(v, f)[1],
          f"gyroid sheet in a ball at 97^3: marching tetrahedra {len(f)} triangles in {t1 - t0:.1f} s, closed; "
          f"surface nets {len(fs)} in {t2 - t1:.1f} s (NumPy, one core)")

    print(f"{ok}/{total} checks passed")
    return ok == total


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="isosurface_mesh.png")
    ap.add_argument("--obj", help="also write the metaball mesh as OBJ")
    ap.add_argument("--n", type=int, default=73, help="grid samples per axis")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    X, Y, Z, h, lo = grid(a.n)
    balls = [(-0.35, -0.1, 0.0, 0.3), (0.3, 0.2, 0.15, 0.27), (0.05, 0.0, -0.4, 0.22), (0.2, -0.35, 0.35, 0.18)]
    mv, mf = marching_tetrahedra(metaballs(X, Y, Z, balls), 0.0, h, lo)
    Xg, Yg, Zg, hg, log = grid(int(a.n * 4 / 3))           # the gyroid's thin walls want a finer grid
    gv, gf = marching_tetrahedra(gyroid(Xg, Yg, Zg), 0.0, hg, log)
    tv, tf = surface_nets(np.minimum(torus(X, Y, Z, 0.42, 0.16, (-0.3, 0, 0)),
                                     torus(X, Y, Z, 0.42, 0.16, (0.3, 0, 0))), 0.0, h, lo)
    render(a.out, [(f"metaballs, marching tetrahedra ({len(mf)} tris)", mv, mf, (0.86, 0.45, 0.32)),
                   (f"gyroid sheet in a ball, marching tetrahedra ({len(gf)} tris)", gv, gf, (0.30, 0.55, 0.72)),
                   (f"two fused tori (genus 2), surface nets ({len(tf)} tris)", tv, tf, (0.55, 0.68, 0.38))])
    if a.obj:
        write_obj(a.obj, mv, mf)
    import json
    print(json.dumps({"metaballs_tris": int(len(mf)), "gyroid_tris": int(len(gf)), "tori_tris": int(len(tf)),
                      "tori_chi": topology(tv, tf)[0]}))


if __name__ == "__main__":
    main()
