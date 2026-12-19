#!/usr/bin/env python3
"""Torus knots as tubes: (p, q) curves on a torus, crossing counts, and twist-free tube frames.

A (p, q) torus knot lies on an unknotted torus and winds p times round the torus's axis and q times round
the tube (Wikipedia, "Torus knot"). With p and q coprime it is a knot; otherwise a link of gcd(p, q)
separate loops. (p, q) and (q, p) are the same knot, p or q = +-1 is the unknot, (2, 3) is the trefoil and
(2, 5) the cinquefoil. Its crossing number is min((p - 1) q, (q - 1) p).

Curve used here (R the torus radius, r the tube radius, phi in [0, 2 pi)):
  x = (R + r cos(q phi)) cos(p phi),  y = (R + r cos(q phi)) sin(p phi),  z = r sin(q phi)
Seen down the z axis this drawing has (p - 1) q crossings, which is the crossing number when p < q.

To sweep a tube along the curve you need a frame (tangent t plus two normals) at every point. The Frenet
frame (from the curvature) is undefined where the curve straightens and twists with the torsion; a
rotation-minimising frame does not twist. Wang, Juttler, Zheng and Liu's double reflection method makes one
from the previous frame with two reflections (fourth-order accurate):
  v1 = x_{i+1} - x_i;  r_L = r_i - 2 (v1 . r_i) v1 / |v1|^2;  t_L = t_i - 2 (v1 . t_i) v1 / |v1|^2
  v2 = t_{i+1} - t_L;  r_{i+1} = r_L - 2 (v2 . r_L) v2 / |v2|^2
On a closed curve the frame comes back turned by some angle; spread that angle evenly along the curve
(Hanson, "Quaternion Frenet Frames") so the tube closes without a seam.

  python3 torus_knots.py --out torus_knots.png
  python3 torus_knots.py --p 3 --q 7 --single knot.png --size 800
  python3 torus_knots.py --p 2 --q 5 --obj cinquefoil.obj     # tube mesh as OBJ
  python3 torus_knots.py --selftest                           # 11 checks

Written from Wikipedia's "Torus knot", the abstract of Wang et al., "Computation of Rotation Minimizing
Frames" (ACM TOG 2008), and Hanson, "Quaternion Frenet Frames" (Indiana TR407); no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- curves
def torus_knot(p, q, n, R=2.0, r=0.8, phase=0.0, span=2 * math.pi):
    phi = np.linspace(0, span, n, endpoint=False) + phase
    rr = R + r * np.cos(q * phi)
    return np.stack([rr * np.cos(p * phi), rr * np.sin(p * phi), r * np.sin(q * phi)], 1)


def components(p, q, n, R=2.0, r=0.8):
    """gcd(p, q) closed loops. The (p, q) formula alone would retrace one (p/g, q/g) loop g times. On the
    torus (axis angle a, tube angle b) the link is q a - p b = 0 mod 2 pi, i.e. q' a - p' b = 2 pi k / g:
    g copies of the (p', q') loop with the tube angle shifted by -2 pi k / (g p')."""
    g = math.gcd(p, q)
    pp, qq = p // g, q // g
    phi = np.linspace(0, 2 * math.pi, n, endpoint=False)
    out = []
    for k in range(g):
        b = qq * phi - 2 * math.pi * k / (g * pp)
        rr = R + r * np.cos(b)
        out.append(np.stack([rr * np.cos(pp * phi), rr * np.sin(pp * phi), r * np.sin(b)], 1))
    return out


def tangents(P):
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    return T / np.linalg.norm(T, axis=1, keepdims=True)


# ---------------------------------------------------------------- frames
def double_reflection(P, T, r0):
    """Rotation-minimising normals along points P with tangents T, starting from normal r0."""
    n = len(P)
    Rn = np.zeros_like(P)
    Rn[0] = r0 - T[0] * (r0 @ T[0])
    Rn[0] /= np.linalg.norm(Rn[0])
    for i in range(n - 1):
        v1 = P[i + 1] - P[i]
        c1 = v1 @ v1
        rL = Rn[i] - 2 / c1 * (v1 @ Rn[i]) * v1
        tL = T[i] - 2 / c1 * (v1 @ T[i]) * v1
        v2 = T[i + 1] - tL
        c2 = v2 @ v2
        Rn[i + 1] = rL - 2 / c2 * (v2 @ rL) * v2 if c2 > 1e-30 else rL
    return Rn


def closing_angle(P, T, Rn):
    """Angle from the transported normal after one loop (one more step) to the starting normal, about t0."""
    v1 = P[0] - P[-1]
    c1 = v1 @ v1
    rL = Rn[-1] - 2 / c1 * (v1 @ Rn[-1]) * v1
    tL = T[-1] - 2 / c1 * (v1 @ T[-1]) * v1
    v2 = T[0] - tL
    c2 = v2 @ v2
    r_end = rL - 2 / c2 * (v2 @ rL) * v2
    b0 = np.cross(T[0], Rn[0])
    return math.atan2(r_end @ b0, r_end @ Rn[0])


def closed_frame(P):
    """Rotation-minimising frame with the closing angle spread evenly so the frame matches at the seam."""
    T = tangents(P)
    a = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    Rn = double_reflection(P, T, np.cross(T[0], a))
    ang = closing_angle(P, T, Rn)
    n = len(P)
    B = np.cross(T, Rn)
    s = -ang * np.arange(n) / n
    N1 = Rn * np.cos(s)[:, None] + B * np.sin(s)[:, None]
    N2 = np.cross(T, N1)
    return T, N1, N2, ang


def frenet(P):
    d1 = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
    d2 = np.roll(P, -1, 0) - 2 * P + np.roll(P, 1, 0)
    T = d1 / np.linalg.norm(d1, axis=1, keepdims=True)
    Nn = d2 - (d2 * T).sum(1, keepdims=True) * T
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    return T, Nn, np.cross(T, Nn)


def twist_rate(T, N1):
    """Mean |rotation of the normal about the tangent| per step."""
    N1n = np.roll(N1, -1, 0)
    Tn = np.roll(T, -1, 0)
    # project the next normal into this point's normal plane, measure its turn about T
    proj = N1n - (N1n * T).sum(1, keepdims=True) * T
    proj /= np.linalg.norm(proj, axis=1, keepdims=True)
    B = np.cross(T, N1)
    ang = np.arctan2((proj * B).sum(1), (proj * N1).sum(1))
    return float(np.abs(ang[:-1]).mean())


# ---------------------------------------------------------------- tube mesh
def tube(P, radius=0.28, m=14):
    T, N1, N2, _ = closed_frame(P)
    th = np.linspace(0, 2 * math.pi, m, endpoint=False)
    ring = np.cos(th)[None, :, None] * N1[:, None, :] + np.sin(th)[None, :, None] * N2[:, None, :]
    V = P[:, None, :] + radius * ring
    return V, ring  # (n, m, 3) vertices and outward normals


def write_obj(V, path):
    n, m, _ = V.shape
    with open(path, "w") as f:
        for v in V.reshape(-1, 3):
            f.write(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}\n")
        for i in range(n):
            for j in range(m):
                a = i * m + j + 1
                b = i * m + (j + 1) % m + 1
                c = ((i + 1) % n) * m + (j + 1) % m + 1
                d = ((i + 1) % n) * m + j + 1
                f.write(f"f {a} {b} {c} {d}\n")
    return n * m


# ---------------------------------------------------------------- diagram crossings
def crossings(P):
    """Crossings of the closed polyline projected on the xy plane; returns list of (i, j, over_is_i)."""
    A = P[:, :2]
    B = np.roll(A, -1, 0)
    n = len(A)
    out = []
    d = B - A
    for i in range(n):
        j = np.arange(i + 2, n if i > 0 else n - 1)
        if len(j) == 0:
            continue
        p, r = A[i], d[i]
        qv, s = A[j], d[j]
        den = r[0] * s[:, 1] - r[1] * s[:, 0]
        ok = np.abs(den) > 1e-15
        qp = qv - p
        t = np.where(ok, (qp[:, 0] * s[:, 1] - qp[:, 1] * s[:, 0]) / np.where(ok, den, 1), -1)
        u = np.where(ok, (qp[:, 0] * r[1] - qp[:, 1] * r[0]) / np.where(ok, den, 1), -1)
        hit = ok & (t >= 0) & (t < 1) & (u >= 0) & (u < 1)
        for jj, tt, uu in zip(j[hit], t[hit], u[hit]):
            zi = P[i, 2] + tt * (P[(i + 1) % n, 2] - P[i, 2])
            zj = P[jj, 2] + uu * (P[(jj + 1) % n, 2] - P[jj, 2])
            out.append((i + tt, jj + uu, zi > zj))
    return out


def alternating(cr, n):
    """Walk the curve; at each crossing passage note over/under; alternating if they alternate."""
    events = []
    for a, b, a_over in cr:
        events.append((a, a_over))
        events.append((b, not a_over))
    events.sort()
    seq = [o for _, o in events]
    return all(seq[i] != seq[(i + 1) % len(seq)] for i in range(len(seq)))


# ---------------------------------------------------------------- render
def view_matrix(tilt=0.95, turn=0.35):
    cz, sz = math.cos(turn), math.sin(turn)
    ct, st = math.cos(tilt), math.sin(tilt)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
    return Rx @ Rz


def draw_tubes(loops, size, colours, radius=0.28, ss=2, stripes=4, tilt=0.95):
    S = size * ss
    im = Image.new("RGB", (S, S), BG)
    dr = ImageDraw.Draw(im)
    M = view_matrix(tilt)
    light = np.array([-0.4, 0.5, 0.75])
    light /= np.linalg.norm(light)
    quads = []
    ext = max(float(np.abs(np.concatenate(loops)).max()), 1e-9) + radius
    sc = S / 2 * 0.92 / ext
    for li, P in enumerate(loops):
        V, Nrm = tube(P, radius)
        Vv = V @ M.T
        Nv = Nrm @ M.T
        n, m, _ = V.shape
        for i in range(n):
            i2 = (i + 1) % n
            for j in range(m):
                j2 = (j + 1) % m
                poly = [Vv[i, j], Vv[i, j2], Vv[i2, j2], Vv[i2, j]]
                nrm = (Nv[i, j] + Nv[i2, j2])
                nrm /= np.linalg.norm(nrm) + 1e-12
                if nrm[2] < -0.05:
                    continue  # faces away
                depth = sum(v[2] for v in poly) / 4
                lam = 0.25 + 0.75 * max(0.0, float(nrm @ light))
                spec = max(0.0, float(nrm @ (light + np.array([0, 0, 1])) / np.linalg.norm(light + np.array([0, 0, 1])))) ** 30
                base = np.array(colours[li % len(colours)], float)
                if stripes and (j * stripes // m) % 2:
                    base *= 0.72
                col = np.clip(base * lam + 255 * 0.5 * spec, 0, 255).astype(int)
                quads.append((depth, [(S / 2 + v[0] * sc, S / 2 - v[1] * sc) for v in poly], tuple(col)))
    quads.sort(key=lambda q: q[0])
    for _, pts, col in quads:
        dr.polygon(pts, fill=col)
    return im.resize((size, size), Image.LANCZOS)


def render(out, n=260):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Torus knots", fill=(200, 200, 210))
    specs = [((2, 3), [(235, 150, 80)], 0.36), ((3, 7), [(110, 190, 240)], 0.2),
             ((2, 4), [(240, 110, 130), (120, 210, 150)], 0.26), ((5, 8), [(200, 170, 250)], 0.13)]
    labels = ("trefoil (2, 3): 3 crossings", "(3, 7): 14 crossings", "(2, 4): a link of 2 loops",
              "(5, 8): 32 crossings")
    for i, ((p, q), cols, rad) in enumerate(specs):
        loops = components(p, q, n * max(1, (p + q) // 4))
        panel = draw_tubes(loops, P, cols, radius=rad)
        x = 20 + i * 245
        im.paste(panel, (x, 40))
        dr.text((x, 284), labels[i], fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 on the torus, closed
    P = torus_knot(3, 7, 4000)
    on = float(np.abs((np.hypot(P[:, 0], P[:, 1]) - 2.0) ** 2 + P[:, 2] ** 2 - 0.64).max())
    closed = float(np.linalg.norm(torus_knot(3, 7, 1, phase=2 * math.pi)[0] - P[0]))
    check("the curve lies on the torus and closes after one turn", on < 1e-12 and closed < 1e-12,
          f"(3, 7): torus equation error {on:.1e}, closure gap {closed:.1e}")

    # 2 links: gcd components
    rows, ok = [], True
    for p, q in ((2, 4), (3, 6), (4, 6), (2, 3)):
        loops = components(p, q, 600)
        g = math.gcd(p, q)
        # distinct: nearest distance between loops stays clear
        sep = min((float(np.min(np.linalg.norm(a[:, None] - b[None, :], axis=2)))
                   for ai, a in enumerate(loops) for b in loops[ai + 1:]), default=float("inf"))
        ok &= len(loops) == g and sep > 0.05
        rows.append(f"({p},{q}): {len(loops)} loops" + (f", closest {sep:.2f}" if g > 1 else ""))
    check("gcd(p, q) separate loops; coprime p, q give one knot", ok, "; ".join(rows))

    # 3 diagram crossings = (p - 1) q, = crossing number when p < q
    rows, ok = [], True
    for p, q in ((2, 3), (2, 5), (2, 7), (3, 4), (3, 5), (3, 7)):
        cr = crossings(torus_knot(p, q, 900))
        cn = min((p - 1) * q, (q - 1) * p)
        ok &= len(cr) == (p - 1) * q == cn
        rows.append(f"({p},{q}) {len(cr)}")
    check("seen down the axis the (p, q) drawing has (p - 1) q crossings = min((p-1)q, (q-1)p) for p < q", ok,
          ", ".join(rows))

    # 4 (q, p) drawn the same way has more crossings; the knot is the same
    cr_qp = len(crossings(torus_knot(3, 2, 900)))
    cr_pq = len(crossings(torus_knot(2, 3, 900)))
    check("(3, 2) drawn down its axis shows 4 crossings, (2, 3) shows 3: same knot, the formula takes the minimum",
          cr_qp == 4 and cr_pq == 3 and min((3 - 1) * 2, (2 - 1) * 3) == 3, f"(3, 2): {cr_qp}, (2, 3): {cr_pq}")

    # 5 alternating diagrams
    alt = {}
    for p, q in ((2, 3), (2, 5), (2, 7), (3, 4), (3, 5)):
        P = torus_knot(p, q, 900)
        alt[(p, q)] = alternating(crossings(P), len(P))
    check("the (2, q) drawings alternate over and under; (3, 4) and (3, 5) do not",
          alt[(2, 3)] and alt[(2, 5)] and alt[(2, 7)] and not alt[(3, 4)] and not alt[(3, 5)],
          ", ".join(f"({p},{q}) {'alternating' if v else 'not'}" for (p, q), v in alt.items()) + " (our measurement)")

    # 6 q-fold symmetry about the axis
    P = torus_knot(3, 7, 2100)
    rot = 2 * math.pi / 7
    Rz = np.array([[math.cos(rot), -math.sin(rot), 0], [math.sin(rot), math.cos(rot), 0], [0, 0, 1]])
    Q = P @ Rz.T
    d = float(np.min(np.linalg.norm(Q[::7, None] - P[None, :], axis=2), axis=1).max())
    Rz3 = np.array([[math.cos(2 * math.pi / 3), -math.sin(2 * math.pi / 3), 0], [math.sin(2 * math.pi / 3), math.cos(2 * math.pi / 3), 0], [0, 0, 1]])
    d3 = float(np.min(np.linalg.norm((P @ Rz3.T)[::7, None] - P[None, :], axis=2), axis=1).max())
    check("a (p, q) knot turns onto itself by 360/q degrees about the axis (it crosses the hole q times)", d < 1e-9 and d3 > 0.1,
          f"(3, 7) turned by 360/7: farthest point from the curve {d:.1e}; by 360/3: {d3:.2f} (our derivation)")

    # 7 double reflection is fourth order (helix, exact RMF known)
    def helix_err(n, a=1.0, b=0.5, L=4 * math.pi):
        t = np.linspace(0, L, n)
        P = np.stack([a * np.cos(t), a * np.sin(t), b * t], 1)
        c = math.hypot(a, b)
        T = np.stack([-a * np.sin(t), a * np.cos(t), np.full_like(t, b)], 1) / c
        N = np.stack([-np.cos(t), -np.sin(t), np.zeros_like(t)], 1)
        B = np.cross(T, N)
        Rn = double_reflection(P, T, N[0])
        tau = b / c ** 2  # torsion; RMF normal turns by -integral(tau ds) against the Frenet normal
        s = t * c
        exact = N * np.cos(-tau * s)[:, None] + B * np.sin(-tau * s)[:, None]
        return float(np.linalg.norm(Rn[-1] - exact[-1]))
    errs = [helix_err(n) for n in (25, 50, 100, 200)]
    order = -np.polyfit(np.log([25, 50, 100, 200]), np.log(errs), 1)[0]
    check("double reflection follows the exact twist-free frame of a helix with fourth-order error",
          3.5 < order < 4.5 and errs[-1] < 1e-6,
          "end error at 25, 50, 100, 200 steps: " + ", ".join(f"{e:.1e}" for e in errs) + f" (order {order:.2f})")

    # 8 rotation-minimising frame twists far less than Frenet
    P = torus_knot(3, 7, 2000)
    T, N1, N2, ang = closed_frame(P)
    Tf, Nf, _ = frenet(P)
    tw_r = twist_rate(T, N1)
    tw_f = twist_rate(Tf, Nf)
    check("the rotation-minimising frame twists far less per step than the Frenet frame", tw_r < 0.2 * tw_f,
          f"(3, 7), 2000 steps: mean turn about the tangent {tw_r:.2e} rad vs Frenet {tw_f:.2e} rad "
          f"(closing angle {math.degrees(ang):.1f} deg spread over the loop)")

    # 9 closed frame: orthonormal and seamless
    ortho = max(float(np.abs((T * N1).sum(1)).max()), float(np.abs((T * N2).sum(1)).max()),
                float(np.abs(np.linalg.norm(N1, axis=1) - 1).max()))
    Tn = T[0]
    # transport the last frame one more step and compare with the first
    v1 = P[0] - P[-1]
    rL = N1[-1] - 2 / (v1 @ v1) * (v1 @ N1[-1]) * v1
    tL = T[-1] - 2 / (v1 @ v1) * (v1 @ T[-1]) * v1
    v2 = T[0] - tL
    r_end = rL - 2 / (v2 @ v2) * (v2 @ rL) * v2
    seam = math.degrees(math.atan2(r_end @ N2[0], r_end @ N1[0]))
    step = math.degrees(ang) / len(P)
    check("after spreading the closing angle the frame is orthonormal and meets itself at the seam",
          ortho < 1e-9 and abs(seam - step) < 1e-6,
          f"orthonormality error {ortho:.1e}; seam mismatch {seam - step:.1e} deg (one ordinary step of the spread is {step:.4f} deg)")

    # 10 OBJ export
    V, _ = tube(torus_knot(2, 5, 300))
    nv = write_obj(V, f"{tmp}/tk.obj")
    txt = open(f"{tmp}/tk.obj").read()
    check("tube mesh exports as a closed quad mesh", txt.count("\nv ") + txt.startswith("v ") == nv == 300 * 14
          and txt.count("\nf ") == 300 * 14, f"{nv} vertices, {txt.count(chr(10) + 'f ')} quads, every ring joined to the next")

    # 11 render
    a = render(f"{tmp}/tk_a.png", 180)
    b = render(f"{tmp}/tk_b.png", 180)
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="torus_knots.png")
    ap.add_argument("--p", type=int, default=2)
    ap.add_argument("--q", type=int, default=3)
    ap.add_argument("--single", help="write one knot here")
    ap.add_argument("--obj", help="write the tube mesh as OBJ")
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    loops = components(a.p, a.q, 400 * max(1, (a.p + a.q) // 4))
    if a.obj:
        n = sum(write_obj(tube(P)[0], a.obj if i == 0 else a.obj.replace(".obj", f"_{i}.obj")) for i, P in enumerate(loops))
        print(f"wrote {a.obj} ({n} vertices, {len(loops)} loop(s))")
    if a.single:
        draw_tubes(loops, a.size, [(235, 150, 80), (110, 190, 240), (240, 110, 130)], radius=0.25).save(a.single)
        print(f"wrote {a.single}")
    if not (a.obj or a.single):
        render(a.out)
        print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
