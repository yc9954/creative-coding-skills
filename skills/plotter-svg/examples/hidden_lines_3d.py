#!/usr/bin/env python3
"""3D scene -> plot-ready line art with hidden lines removed, by casting a ray from every sample of every line
towards the eye (the approach of Michael Fogleman's ln engine: lines on the surfaces, chopped at a small step,
a sample is drawn only if nothing lies between it and the camera).

python3 hidden_lines_3d.py --seed 2 --out hidden_lines_3d.svg
python3 hidden_lines_3d.py --selftest

Scene: a UV sphere, a torus and a striped box on a gridded floor, as triangle meshes. Lines are mesh edges and
surface stripes (they lie on the triangles), plus the sphere's and torus's mesh contours: edges between a
front-facing and a back-facing triangle, as defined in Benard and Hertzmann's "Line Drawings from 3D Models". Visibility: Moeller-Trumbore ray/triangle tests, vectorised with
numpy, with a per-object bounding-sphere test first; the ray starts eps along its direction so a sample does not
hit its own triangle. The self-test compares the result with analytic visibility and with a depth-buffer method.
numpy only (+ this skill's plotsvg.py).
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402


# ---------- meshes and lines ----------

def uv_sphere(c, r, nu=36, nv=18):
    """Triangles plus the mesh's own latitude and longitude polylines (which lie exactly on the mesh)."""
    u = np.linspace(0, 2 * np.pi, nu + 1)
    v = np.linspace(0, np.pi, nv + 1)
    P = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones_like(u))], -1) * r + c
    tris = []
    for i in range(nv):
        for j in range(nu):
            a, b, cc, d = P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]
            if i > 0:
                tris.append((a, b, cc))
            if i < nv - 1:
                tris.append((a, cc, d))
    lines = [P[i] for i in range(1, nv)] + [P[:, j] for j in range(0, nu, 2)]
    return np.array(tris), lines


def torus(c, R, r, nu=48, nv=20, tilt=0.6):
    u = np.linspace(0, 2 * np.pi, nu + 1)
    v = np.linspace(0, 2 * np.pi, nv + 1)
    U, Vv = np.meshgrid(u, v, indexing="ij")
    P = np.stack([(R + r * np.cos(Vv)) * np.cos(U), (R + r * np.cos(Vv)) * np.sin(U), r * np.sin(Vv)], -1)
    ct, st = math.cos(tilt), math.sin(tilt)
    P = P @ np.array([[1, 0, 0], [0, ct, st], [0, -st, ct]]) + c
    tris = []
    for i in range(nu):
        for j in range(nv):
            a, b, cc, d = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]
            tris += [(a, b, cc), (a, cc, d)]
    lines = [P[i] for i in range(0, nu, 2)]
    return np.array(tris), lines


def box(c, s, stripes=9, rot=0.5):
    cr, sr = math.cos(rot), math.sin(rot)
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    corners = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    T = lambda q: (np.asarray(q) * s) @ Rz.T + c  # noqa: E731
    faces = [((-1, -1, -1), (1, 0, 0), (0, 1, 0)), ((-1, -1, 1), (1, 0, 0), (0, 1, 0)),
             ((-1, -1, -1), (1, 0, 0), (0, 0, 1)), ((-1, 1, -1), (1, 0, 0), (0, 0, 1)),
             ((-1, -1, -1), (0, 1, 0), (0, 0, 1)), ((1, -1, -1), (0, 1, 0), (0, 0, 1))]
    tris, lines = [], []
    for o, e1, e2 in faces:
        o, e1, e2 = np.array(o, float), 2 * np.array(e1, float), 2 * np.array(e2, float)
        q = [T(o), T(o + e1), T(o + e1 + e2), T(o + e2)]
        tris += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        lines.append(np.array(q + [q[0]]))
        for k in range(1, stripes):
            f = k / stripes
            lines.append(np.array([T(o + f * e1), T(o + f * e1 + e2)]))
    del corners
    return np.array(tris), lines


def floor(z, half, n):
    tris = np.array([[(-half, -half, z), (half, -half, z), (half, half, z)], [(-half, -half, z), (half, half, z), (-half, half, z)]], float)
    g = np.linspace(-half, half, n)
    lines = [np.array([[x, -half, z], [x, half, z]]) for x in g] + [np.array([[-half, y, z], [half, y, z]]) for y in g]
    return tris, lines


# ---------- contours (silhouettes) ----------

def mesh_contours(tris, eye, dec=9):
    """Mesh edges shared by a front-facing and a back-facing triangle, (c - p) . n > 0 for front (Benard and
    Hertzmann's definition of the mesh contour generator). Returns 2-point segments."""
    V = np.round(tris.reshape(-1, 3), dec)
    keys, inv = np.unique(V, axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    front = np.einsum("ij,ij->i", n, eye[None] - tris[:, 0]) > 0
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    face = np.tile(np.arange(len(F)), 3)
    e.sort(1)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, face = e[order], face[order]
    same = np.all(e[1:] == e[:-1], axis=1)
    i = np.nonzero(same)[0]
    flip = front[face[i]] != front[face[i + 1]]
    return [keys[e[k]] for k in i[flip]]


def interp_contours(tris, eye, normal_fn):
    """Zero set of g = n(p) . (c - p) / |c - p| with exact vertex normals, linear inside each triangle
    (our implementation): one segment per triangle whose vertex signs differ."""
    P = tris.reshape(-1, 3)
    d = eye[None] - P
    g = (np.einsum("ij,ij->i", normal_fn(P), d) / np.linalg.norm(d, axis=1)).reshape(-1, 3)
    segs = []
    for t, gv in zip(tris, g):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (gv[a] > 0) != (gv[b] > 0):
                w = gv[a] / (gv[a] - gv[b])
                pts.append(t[a] + w * (t[b] - t[a]))
        if len(pts) == 2:
            segs.append(np.array(pts))
    return segs


# ---------- visibility ----------

def ray_hits(O, D, tris, tmax, eps=1e-9):
    """Moeller-Trumbore for every ray (rows of O, D) against every triangle; True where some hit has eps < t < tmax."""
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    e1, e2 = v1 - v0, v2 - v0
    hit = np.zeros(len(O), bool)
    for s in range(0, len(O), 2048):
        o, dd, tm = O[s:s + 2048, None, :], D[s:s + 2048, None, :], tmax[s:s + 2048, None]
        pv = np.cross(dd, e2[None])
        det = np.einsum("ijk,jk->ij", pv, e1)
        ok = np.abs(det) > 1e-14
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = o - v0[None]
        u = np.einsum("ijk,ijk->ij", tv, pv) * inv
        qv = np.cross(tv, e1[None])
        v = np.einsum("ijk,ijk->ij", dd, qv) * inv
        t = np.einsum("ijk,jk->ij", qv, e2) * inv
        h = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > eps) & (t < tm)
        hit[s:s + 2048] = h.any(1)
    return hit


def ray_hit_scalar(o, d, a, b, c, tmax, eps=1e-9):
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = float(np.dot(e1, p))
    if abs(det) <= 1e-14:
        return False, None
    tv = o - a
    u = float(np.dot(tv, p)) / det
    q = np.cross(tv, e1)
    v = float(np.dot(d, q)) / det
    t = float(np.dot(e2, q)) / det
    return (u >= 0 and v >= 0 and u + v <= 1 and eps < t < tmax), t


def visible(points, eye, objects, eps=1e-6):
    """points (n, 3); objects = list of triangle arrays. Bounding-sphere test per object, then triangles."""
    d = eye[None] - points
    dist = np.linalg.norm(d, axis=1)
    D = d / dist[:, None]
    O = points + eps * D
    hidden = np.zeros(len(points), bool)
    for tris in objects:
        c = tris.reshape(-1, 3).mean(0)
        rad = np.linalg.norm(tris.reshape(-1, 3) - c, axis=1).max() + 1e-9
        oc = O - c
        b = np.einsum("ij,ij->i", oc, D)
        disc = b * b - (np.einsum("ij,ij->i", oc, oc) - rad * rad)
        cand = (~hidden) & (disc > 0) & (-b + np.sqrt(np.maximum(disc, 0)) > 0)
        if cand.any():
            idx = np.nonzero(cand)[0]
            hidden[idx] |= ray_hits(O[idx], D[idx], tris, dist[idx] - eps)
    return ~hidden


def chop(line, step):
    out = [line[0]]
    for a, b in zip(line[:-1], line[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * (k / n) for k in range(1, n + 1)]
    return np.array(out)


class Camera:
    def __init__(self, eye, target, up, fovy, width, height, margin):
        self.eye = np.asarray(eye, float)
        f = np.asarray(target, float) - self.eye
        f /= np.linalg.norm(f)
        r = np.cross(f, up); r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.f, self.r, self.u = f, r, u
        self.k = 1 / math.tan(math.radians(fovy) / 2)
        self.W, self.H, self.m = width, height, margin

    def depth(self, P):
        return (P - self.eye) @ self.f

    def ndc(self, P):
        q = P - self.eye
        z = q @ self.f
        return np.stack([self.k * (q @ self.r) / z, self.k * (q @ self.u) / z], -1)

    def page(self, P):
        n = self.ndc(P)
        s = (min(self.W, self.H) - 2 * self.m) / 2
        return np.stack([self.W / 2 + s * n[:, 0], self.H / 2 - s * n[:, 1]], -1)


def visible_runs(line3d, cam, objects, step, eps=1e-6):
    pts = chop(line3d, step)
    vis = visible(pts, cam.eye, objects, eps)
    runs, cur = [], []
    for p, v in zip(pts, vis):
        if v:
            cur.append(p)
        elif len(cur) > 1:
            runs.append(np.array(cur)); cur = []
        else:
            cur = []
    if len(cur) > 1:
        runs.append(np.array(cur))
    return runs, pts, vis


# ---------- depth-buffer method (for comparison) ----------

def zbuffer(objects, cam, res):
    Z = np.full((res, res), np.inf)
    for tris in objects:
        n = cam.ndc(tris.reshape(-1, 3)).reshape(-1, 3, 2)
        z = cam.depth(tris.reshape(-1, 3)).reshape(-1, 3)
        pix = (n + 1) / 2 * res
        for (a, b, c), (za, zb, zc) in zip(pix, z):
            x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(res - 1, math.ceil(max(a[0], b[0], c[0]))))
            y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(res - 1, math.ceil(max(a[1], b[1], c[1]))))
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5, indexing="xy")
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-12:
                continue
            w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
            w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            iz = w0 / za + w1 / zb + w2 / zc            # perspective-correct: 1/z is linear in screen space
            zz = np.where(m, 1 / np.where(m, iz, 1), np.inf)
            sub = Z[y0:y1 + 1, x0:x1 + 1]
            np.minimum(sub, zz, out=sub)
    return Z


def zbuffer_visible(points, cam, Z, bias):
    res = Z.shape[0]
    n = cam.ndc(points)
    ix = np.clip(((n[:, 0] + 1) / 2 * res).astype(int), 0, res - 1)
    iy = np.clip(((n[:, 1] + 1) / 2 * res).astype(int), 0, res - 1)
    return cam.depth(points) <= Z[iy, ix] * (1 + bias)


# ---------- scene ----------

def scene(seed, eye=None):
    """Meshes plus their surface lines; with an eye position the sphere's and torus's mesh contours are added."""
    rng = np.random.default_rng(seed)
    objs, lines = [], []
    s_t, s_l = uv_sphere(np.array([-0.9, 0.4, 1.0]), 1.0)
    t_t, t_l = torus(np.array([1.5, 0.9, 0.95]), 0.85, 0.3, tilt=rng.uniform(0.4, 0.9))
    b_t, b_l = box(np.array([0.5, -1.4, 0.6]), 0.6, stripes=int(rng.integers(6, 11)), rot=rng.uniform(0, 1.5))
    f_t, f_l = floor(0.0, 3.2, 17)
    for t, l in ((s_t, s_l), (t_t, t_l), (b_t, b_l), (f_t, f_l)):
        objs.append(t); lines += l
    if eye is not None:
        lines += mesh_contours(s_t, eye) + mesh_contours(t_t, eye)
    return objs, lines


def render_svg(out, seed, paper="a4", step=0.02):
    d = ps.Drawing(paper, landscape=True)
    d.layer(1, "ink", "#1b1b1f", 0.3)
    cam = Camera([8.5, -7.0, 5.6], [0.3, 0.0, 0.5], [0, 0, 1], 36, d.width, d.height, 12)
    objs, lines = scene(seed, cam.eye)
    total = drawn = 0
    for L in lines:
        runs, pts, vis = visible_runs(L, cam, objs, step)
        total += len(pts); drawn += int(vis.sum())
        for r in runs:
            d.add_many(ps.clip_to_rect([cam.page(r)], 12, 12, d.width - 12, d.height - 12), layer=1)
    res = d.save(out, simplify_tol=0.02)
    res["samples"] = total
    res["visible_samples"] = drawn
    return res


# ---------- self-test ----------

def selftest():
    bad = total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("PASS " if ok else "FAIL ") + msg)
        bad += not ok

    rng = np.random.default_rng(0)
    tri = rng.normal(size=(400, 3, 3))
    O = rng.normal(size=(400, 3)) * 2
    D = tri.mean(1) + rng.normal(size=(400, 3)) * 0.6 - O      # aimed near each triangle: about half hit
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    agree = 0
    for i in range(400):
        vec = ray_hits(O[i:i + 1], D[i:i + 1], tri[i:i + 1], np.array([1e9]))[0]
        ref, _ = ray_hit_scalar(O[i], D[i], *tri[i], 1e9)
        agree += vec == ref
    nhits = int(sum(ray_hit_scalar(O[i], D[i], *tri[i], 1e9)[0] for i in range(400)))
    check(agree == 400 and 100 < nhits < 300, f"vectorised Moeller-Trumbore = scalar reference on 400 random ray/triangle pairs ({nhits} hits)")

    eye = np.array([0.0, -6.0, 2.0])
    st, sl = uv_sphere(np.zeros(3), 1.0, 72, 36)
    pts = np.concatenate([chop(L, 0.01) for L in sl])
    vis = visible(pts, eye, [st])
    nrm = pts / np.linalg.norm(pts, axis=1, keepdims=True)
    front = np.einsum("ij,ij->i", nrm, eye[None] - pts) > 0
    mis = vis != front
    cosang = np.einsum("ij,ij->i", nrm, (eye[None] - pts) / np.linalg.norm(eye[None] - pts, axis=1, keepdims=True))
    band = np.abs(cosang[mis]).max() if mis.any() else 0.0
    check(mis.mean() < 0.02 and band < 0.06,
          f"one sphere (72 x 36 mesh, {len(pts)} samples on its own edges): ray-cast visibility = analytic front-facing test on "
          f"{100 * (1 - mis.mean()):.2f}% of samples; the {int(mis.sum())} disagreements all sit within |cos| < {band:.3f} of the silhouette")

    sph_c, R = np.array([0.0, 0.0, 1.0]), 1.0
    st, _ = uv_sphere(sph_c, R, 72, 36)
    g = np.linspace(-3, 3, 31)
    gl = [np.array([[x, -3, 0], [x, 3, 0]]) for x in g] + [np.array([[-3, y, 0], [3, y, 0]]) for y in g]
    eye2 = np.array([0.3, -7.0, 4.0])
    P = np.concatenate([chop(L, 0.01) for L in gl])
    v_mesh = visible(P, eye2, [st])
    Dd = eye2[None] - P
    tm = np.linalg.norm(Dd, axis=1); Dd /= tm[:, None]
    oc = P - sph_c
    b = np.einsum("ij,ij->i", oc, Dd); cc = np.einsum("ij,ij->i", oc, oc) - R * R
    disc = b * b - cc
    t1 = -b - np.sqrt(np.maximum(disc, 0))
    v_true = ~((disc > 0) & (t1 > 0) & (t1 < tm))
    mm = v_mesh != v_true
    check(mm.mean() < 0.005 and (~v_true).sum() > 500,
          f"floor grid behind a sphere: {int((~v_true).sum())} of {len(P)} samples hidden by the analytic sphere; the 72 x 36 mesh agrees on "
          f"{100 * (1 - mm.mean()):.2f}% (mismatches are the facets' chord gap at the occluder's edge)")

    vis0 = visible(pts, eye, [uv_sphere(np.zeros(3), 1.0, 72, 36)[0]], eps=0.0)
    acne0 = float((front & ~vis0).mean() / front.mean())
    check(acne0 < 0.02 and abs(float((vis != front).mean()) - float((vis0 != front).mean())) < 0.01,
          f"eps along the ray: with eps = 0 only {100 * acne0:.2f}% of front samples are lost to self-hits (the t > 0 test rejects most), "
          "so 1e-6 is enough for samples that lie on the mesh")

    objs, lines = scene(2)
    cam = Camera([7.5, -6.0, 5.2], [0.2, 0.0, 0.7], [0, 0, 1], 34, 210, 297, 18)
    pts = np.concatenate([chop(L, 0.05) for L in lines])
    ref = visible(pts, cam.eye, objs)
    Z = zbuffer(objs, cam, 768)
    rows = []
    for bias in (0.0, 1e-4, 1e-3, 1e-2, 5e-2):
        zv = zbuffer_visible(pts, cam, Z, bias)
        rows.append((bias, float((zv != ref).mean()), float((zv & ~ref).mean()), float((~zv & ref).mean())))
    best = min(rows, key=lambda r: r[1])
    check(rows[0][3] > 0.05 and best[1] < rows[0][1] and best[1] > 0.005 and rows[-1][2] > best[2],
          "depth-buffer visibility (768 x 768, perspective-correct depth) against ray casting on the full scene: disagreement "
          + ", ".join(f"bias {b:g} {100 * e:.1f}% ({100 * fv:.1f}% wrongly shown, {100 * fh:.1f}% wrongly hidden)" for b, e, fv, fh in rows)
          + "; no bias removes both errors, which is why ray casting is used here")

    C0, R0, eye3 = np.zeros(3), 1.0, np.array([0.3, -5.0, 1.5])
    s36, _ = uv_sphere(C0, R0, 36, 18)
    ms = mesh_contours(s36, eye3)
    isg = interp_contours(s36, eye3, lambda P: (P - C0) / np.linalg.norm(P - C0, axis=1, keepdims=True))
    dd = np.linalg.norm(eye3 - C0)
    uu = (eye3 - C0) / dd
    gen = lambda segs: np.abs((np.concatenate([chop(q, 0.01) for q in segs]) - C0) @ uu - R0 * R0 / dd).max() / R0  # noqa: E731
    cam3 = Camera(eye3, C0, [0, 0, 1], 30, 200, 200, 10)
    ww = np.cross(uu, [0, 0, 1]); ww /= np.linalg.norm(ww); vv = np.cross(uu, ww)
    rho, cc = math.sqrt(R0 * R0 - (R0 * R0 / dd) ** 2), C0 + uu * R0 * R0 / dd
    th = np.linspace(0, 2 * np.pi, 721)
    c2 = cam3.page(cc[None])[0]
    r2 = np.linalg.norm(cam3.page(cc + rho * (np.outer(np.cos(th), ww) + np.outer(np.sin(th), vv))) - c2, axis=1).mean()
    dev = lambda segs: np.abs(np.linalg.norm(cam3.page(np.concatenate([chop(q, 0.01) for q in segs])) - c2, axis=1) - r2).max() / r2  # noqa: E731
    check(len(ms) > 30 and gen(isg) < gen(ms) / 20 and dev(ms) < 0.01 and dev(isg) < 0.01,
          f"contours of a 36 x 18 sphere seen from {np.round(eye3, 1).tolist()}: the mesh contour ({len(ms)} edges between front and back faces) lies up to "
          f"{gen(ms):.4f} R off the true contour generator along the view axis, the interpolated contour ({len(isg)} segments, zero set of n . v) "
          f"{gen(isg):.4f} R; on the page both trace the true apparent circle within {100 * max(dev(ms), dev(isg)):.2f}% of its radius")

    PM = np.concatenate([chop(q, 0.01) for q in ms])
    PI = np.concatenate([chop(q, 0.01) for q in isg])
    nI = (PI - C0) / np.linalg.norm(PI - C0, axis=1, keepdims=True)
    vm = visible(PM, eye3, [s36]).mean()
    vi = visible(PI, eye3, [s36]).mean()
    vi2 = visible(PI, eye3, [s36], eps=1e-2).mean()
    vo = visible(PI + 0.005 * nI, eye3, [s36]).mean()
    check(vm == 1.0 and vi < 0.7 and vi2 < 0.7 and vo == 1.0,
          f"contour visibility on the lone sphere (all of it should show): mesh contour edges {100 * vm:.1f}% visible; interpolated contour points "
          f"lie on facets at grazing angles and only {100 * vi:.1f}% pass the ray test ({100 * vi2:.1f}% with eps 1e-2 along the ray); pushed 0.005 R "
          f"out along the normal, {100 * vo:.1f}% (our measurement). The scene uses mesh contours")

    import tempfile
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "h.svg")
    r = render_svg(out, 2)
    _, _, back = ps.read_svg(out)
    allpts = np.concatenate([np.concatenate(p) for p in back.values()])
    inside = (allpts[:, 0] >= 12 - 1e-6).all() and (allpts[:, 0] <= 285 + 1e-6).all() and (allpts[:, 1] >= 12 - 1e-6).all() and (allpts[:, 1] <= 198 + 1e-6).all()
    frac = r["visible_samples"] / r["samples"]
    _, plain = scene(2)
    objs2, withc = scene(2, Camera([8.5, -7.0, 5.6], [0.3, 0.0, 0.5], [0, 0, 1], 36, 297, 210, 12).eye)
    extra = withc[len(plain):]
    camx = Camera([8.5, -7.0, 5.6], [0.3, 0.0, 0.5], [0, 0, 1], 36, 297, 210, 12)
    cv = np.concatenate([visible_runs(q, camx, objs2, 0.02)[2] for q in extra])
    check(inside and 0.2 < frac < 0.9 and r["after"]["penup_mm"] <= r["before"]["penup_mm"] and len(extra) > 50 and 0.2 < cv.mean() < 1.0,
          f"scene to SVG: {r['samples']} samples, {100 * frac:.1f}% visible, {r['after']['paths']} paths, draw {r['after']['draw_mm']:.0f} mm, "
          f"pen-up {r['before']['penup_mm']:.0f} -> {r['after']['penup_mm']:.0f} mm after merge and sort; read back inside the 12 mm margin of A4 landscape; "
          f"the sphere's and torus's {len(extra)} contour edges add outlines, {100 * cv.mean():.0f}% of their samples visible")
    print(f"{total - bad}/{total} checks passed")
    return bad == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--out", default="hidden_lines_3d.svg")
    ap.add_argument("--paper", default="a4")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    print(json.dumps(render_svg(a.out, a.seed, a.paper)))


if __name__ == "__main__":
    main()
