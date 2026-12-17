#!/usr/bin/env python3
"""Checks for examples/mandelbulb.frag: a numpy copy of its distance estimate, tested against the set
itself (escape-time membership), plus a pixel comparison of the shader's hit mask with a numpy tracer.

  python3 check_mandelbulb.py            # 10 checks; renders the shader with render.mjs (needs node)
  python3 check_mandelbulb.py --no-gl    # skip the shader comparison (9 checks)
"""
import os
import re
import subprocess
import sys
import tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.path.join(os.path.dirname(HERE), "examples", "mandelbulb.frag")
N = 8.0


def tri_pow(w, n=N):
    """White/Nylander triplex power with theta from the +z axis, phi = atan2(y, x)."""
    r = np.linalg.norm(w, axis=-1)
    th = np.arccos(np.clip(w[..., 2] / np.maximum(r, 1e-300), -1, 1)) * n
    ph = np.arctan2(w[..., 1], w[..., 0]) * n
    rn = r ** n
    return np.stack([rn * np.sin(th) * np.cos(ph), rn * np.sin(th) * np.sin(ph), rn * np.cos(th)], -1)


def de(c, iters=10, bail=2.0, n=N):
    """Same loop as bulb() in the shader: returns (distance estimate, trap)."""
    c = np.asarray(c, float)
    w = c.copy()
    dr = np.ones(c.shape[:-1])
    trap = (w * w).sum(-1)
    live = np.ones(c.shape[:-1], bool)
    for _ in range(iters):
        r = np.linalg.norm(w, axis=-1)
        live &= r <= bail
        if not live.any():
            break
        wn = tri_pow(w[live], n) + c[live]
        dr[live] = n * r[live] ** (n - 1) * dr[live] + 1
        w[live] = wn
        trap[live] = np.minimum(trap[live], (wn * wn).sum(-1))
    r = np.linalg.norm(w, axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        d = 0.5 * np.log(r) * r / dr
    return d, trap


def inside(c, iters=40, n=N):
    """Escape-time membership: the orbit of 0 under w^n + c stays within radius 2 for `iters` steps."""
    c = np.asarray(c, float)
    w = np.zeros_like(c)
    alive = np.ones(c.shape[:-1], bool)
    for _ in range(iters):
        w[alive] = tri_pow(w[alive], n) + c[alive]
        alive &= np.linalg.norm(w, axis=-1) <= 2.0
    return alive


def camera(t, res):
    a = 0.6 + 0.15 * t
    ro = 4.0 * np.array([np.cos(a) * np.cos(0.45), np.sin(0.45), np.sin(a) * np.cos(0.45)])
    ww = -ro / np.linalg.norm(ro)
    uu = np.cross(ww, [0, 1, 0]); uu /= np.linalg.norm(uu)
    vv = np.cross(uu, ww)
    f = float(re.search(r"uv\.y\*vv \+ ([0-9.]+)\*ww", open(FRAG).read()).group(1))
    px = np.arange(res) + 0.5
    X, Y = np.meshgrid(px, px)
    u = (X - 0.5 * res) / res
    v = (Y - 0.5 * res) / res
    rd = u[..., None] * uu + v[..., None] * vv + f * ww
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)
    return ro, rd.reshape(-1, 3)


def trace(ro, rd, steps=200):
    """Numpy copy of the shader's march: clip to radius 1.25, step by the estimate, hit when d < 5e-4 t."""
    b = rd @ ro
    c = ro @ ro - 1.25 ** 2
    h = b * b - c
    ok = h >= 0
    sq = np.sqrt(np.maximum(h, 0))
    t = np.maximum(-b - sq, 0)
    t1 = -b + sq
    act = ok & (t1 > 0)
    hit = np.zeros(len(rd), bool)
    for _ in range(steps):
        if not act.any():
            break
        idx = np.flatnonzero(act)
        p = ro + rd[idx] * t[idx, None]
        d, _ = de(p[:, [0, 2, 1]])
        got = d < 5e-4 * t[idx]
        hit[idx[got]] = True
        t[idx[~got]] += d[~got]
        act[idx[got]] = False
        act[idx[~got]] &= t[idx[~got]] <= t1[idx[~got]]
    return hit, t


def main():
    use_gl = "--no-gl" not in sys.argv
    rng = np.random.default_rng(3)
    res = []

    def check(name, ok, detail):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    # 1. triplex power: |w^n| = |w|^n, power 1 is the identity, power 2 on the xz half-plane (y = 0, x >= 0)
    #    doubles the polar angle like a complex square
    w = rng.normal(size=(1000, 3))
    e1 = np.abs(np.linalg.norm(tri_pow(w), axis=-1) - np.linalg.norm(w, axis=-1) ** 8).max() / 1e3
    rel = np.abs(np.linalg.norm(tri_pow(w), axis=-1) / np.linalg.norm(w, axis=-1) ** 8 - 1).max()
    e2 = np.abs(tri_pow(w, 1) - w).max()
    q = np.stack([np.abs(w[:, 0]), np.zeros(1000), w[:, 2]], -1)
    zc = (q[:, 2] + 1j * q[:, 0]) ** 2                    # z + i x, angle from +z
    e3 = np.abs(tri_pow(q, 2)[:, [2, 0]] - np.stack([zc.real, zc.imag], -1))
    e3 = e3[np.abs(np.angle(zc)) < np.pi - 1e-6].max()
    check("triplex power", rel < 1e-12 and e2 < 1e-12 and e3 < 1e-9,
          f"| |w^8| / |w|^8 - 1 | max {rel:.1e}; w^1 = w to {e2:.1e}; power 2 on a half-plane = complex square to {e3:.1e}")

    # 2. known points and the bounding sphere the shader clips to
    pts = np.array([[0, 0, 0], [0.5, 0, 0], [0, 0, -0.9], [1.3, 0, 0], [0, 0, 1.3], [2, 2, 2]], float)
    ins = inside(pts)
    dirs = rng.normal(size=(4000, 3)); dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
    rs = np.linspace(0, 1.5, 301)
    m = inside((dirs[:, None, :] * rs[None, :, None]).reshape(-1, 3), 30).reshape(4000, 301)
    rmax = (m * rs).max()
    check("membership and bound", list(ins) == [True, True, True, False, False, False] and rmax < 1.25,
          f"inside: origin, (0.5,0,0), (0,0,-0.9); outside: (1.3,0,0), (0,0,1.3), (2,2,2); farthest inside point "
          f"on 4000 rays at radius {rmax:.3f} < 1.25 clip sphere")

    # 3. 7-fold symmetry about z for power 8 (rotation by 2pi/(n-1)), mirror in y; no mirror in z
    c = rng.uniform(-1.2, 1.2, size=(60000, 3))
    base = inside(c, 30)
    def rotz(p, a):
        ca, sa = np.cos(a), np.sin(a)
        return np.stack([ca * p[:, 0] - sa * p[:, 1], sa * p[:, 0] + ca * p[:, 1], p[:, 2]], -1)
    a7 = (inside(rotz(c, 2 * np.pi / 7), 30) == base).mean()
    a8 = (inside(rotz(c, 2 * np.pi / 8), 30) == base).mean()
    my = (inside(c * [1, -1, 1], 30) == base).mean()
    mz = (inside(c * [1, 1, -1], 30) == base).mean()
    check("symmetry", a7 > 0.999 and my > 0.999 and a8 < 0.995 and mz < 0.995,
          f"membership agrees after 2pi/7 turn {a7:.4f}, y-mirror {my:.4f}; not after 2pi/8 turn {a8:.4f} or "
          f"z-mirror {mz:.4f} (fraction inside {base.mean():.3f})")

    # 4. the estimate is near zero on the surface and grows away from it: bisect the boundary on rays
    #    from outside toward the origin, then read the estimate at offsets along the ray
    d0 = rng.normal(size=(600, 3)); d0 /= np.linalg.norm(d0, axis=-1, keepdims=True)
    lo = np.zeros(600); hi = np.full(600, 1.3)              # lo inside (origin), hi outside
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        ii = inside(d0 * mid[:, None], 60)
        lo = np.where(ii, mid, lo); hi = np.where(ii, hi, mid)
    surf = d0 * hi[:, None]
    ests = [np.median(de(surf + d0 * s)[0]) for s in (0.0, 0.01, 0.05, 0.2)]
    check("estimate vs distance", ests[0] < 2e-3 and ests[1] < ests[2] < ests[3],
          "median estimate at 0 / 0.01 / 0.05 / 0.2 outside the bisected surface: "
          + " / ".join(f"{e:.4f}" for e in ests))

    # 5. conservative: no point of the set lies inside the ball the estimate promises is empty. Points whose
    #    orbit has not escaped after 10 steps get an estimate <= 0 or a tiny one; the shader counts those as
    #    hits, so only estimates above 3e-3 promise a gap (the march stops at 5e-4 t, and t < 5.25 here).
    out = c[~base][:3000]
    dist, _ = de(out)
    v = rng.normal(size=(3000, 60, 3)); v /= np.linalg.norm(v, axis=-1, keepdims=True)
    s = rng.random((3000, 60, 1)) ** (1 / 3)
    probes = (out[:, None, :] + v * s * np.abs(dist)[:, None, None]).reshape(-1, 3)
    bad = inside(probes, 40).reshape(3000, 60).any(1)
    half = (inside((out[:, None, :] + v * s * 0.5 * np.abs(dist)[:, None, None]).reshape(-1, 3), 40)
            .reshape(3000, 60).any(1))
    big = dist > 3e-3
    check("estimate is safe to step", half[big].sum() == 0 and bad[big].mean() < 0.005,
          f"3000 outside points, 60 probes each: of the {big.sum()} with estimate > 3e-3, {bad[big].sum()} have a "
          f"set point inside the promised ball (worst estimate {dist[big & bad].max() if (big & bad).any() else float('nan'):.1e}) "
          f"and {half[big].sum()} inside half of it; {(~big).sum()} points have estimate <= 3e-3 "
          f"({(dist <= 0).sum()} of them <= 0: not escaped after 10 steps)")

    # 6. no tunnelling: on random rays the traced hit never lies past the first crossing found by a fine scan
    ro6 = rng.normal(size=(400, 3)); ro6 = 3.0 * ro6 / np.linalg.norm(ro6, axis=-1, keepdims=True)
    tgt = rng.uniform(-0.5, 0.5, size=(400, 3))
    rd6 = tgt - ro6; rd6 /= np.linalg.norm(rd6, axis=-1, keepdims=True)
    ts = np.arange(1.5, 4.5, 0.002)
    first = np.full(400, np.inf)
    for i in range(400):
        mm = inside((ro6[i] + rd6[i] * ts[:, None])[:, [0, 2, 1]], 10)
        if mm.any():
            first[i] = ts[mm.argmax()]
    th = np.zeros(400); ht = np.zeros(400, bool)
    for i in range(400):
        h1, t1 = trace(ro6[i], rd6[i:i + 1])
        ht[i], th[i] = h1[0], t1[0]
    past = (ht & (th > first + 0.004)).sum()
    missed = (~ht & np.isfinite(first)).sum()
    check("no tunnelling", past == 0 and missed <= 4,
          f"400 rays: {np.isfinite(first).sum()} cross the set on a 0.002 scan, {ht.sum()} traced hits; hits past "
          f"the first crossing {past}; crossings the tracer missed {missed} (thin spikes thinner than the scan step "
          f"can go either way)")

    # 7. more iterations sharpen the estimate near the surface and change little far away
    near = surf + d0 * 0.002
    far = surf + d0 * 0.3
    dn = [np.median(np.abs(de(near, it)[0] - de(near, 30)[0])) for it in (4, 10)]
    df = np.median(np.abs(de(far, 4)[0] - de(far, 30)[0]))
    check("iterations", dn[1] < dn[0] and df < 1e-3,
          f"median change vs 30 iterations near the surface: 4 its {dn[0]:.1e}, 10 its {dn[1]:.1e}; at 0.3 away "
          f"with 4 its {df:.1e}")

    # 8. sphere-traced hits land on the surface: every hit point's estimate is tiny and a short step back
    #    along the ray is outside the set
    ro, rd = camera(2.0, 96)
    hit, t = trace(ro, rd)
    hp = (ro + rd[hit] * t[hit, None])[:, [0, 2, 1]]
    back = (ro + rd[hit] * (t[hit, None] - 0.02))[:, [0, 2, 1]]
    hs = hp[::2]
    vb = rng.normal(size=(len(hs), 200, 3)); vb /= np.linalg.norm(vb, axis=-1, keepdims=True)
    sb = rng.random((len(hs), 200, 1)) ** (1 / 3) * 0.02
    near = inside((hs[:, None, :] + vb * sb).reshape(-1, 3), 10).reshape(len(hs), 200).any(1).mean()
    out_back = (~inside(back, 10)).mean()
    dh = de(hp)[0]
    check("traced hits on the surface", hit.mean() > 0.2 and near > 0.97 and out_back > 0.97 and dh.max() < 3e-3,
          f"96x96 view: {hit.sum()} hits ({hit.mean() * 100:.1f}%); estimate at hits max {dh.max():.1e}; set within "
          f"0.02 of {near * 100:.1f}% of hits (200 probes, every 2nd hit); 0.02 back along the ray outside {out_back * 100:.1f}%")

    # 9. normals from the estimate gradient face the camera at hits
    eps = 1e-4
    g = np.stack([de(hp + eps * np.eye(3)[k])[0] - de(hp - eps * np.eye(3)[k])[0] for k in range(3)], -1)
    g /= np.linalg.norm(g, axis=-1, keepdims=True) + 1e-300
    facing = ((g[:, [0, 2, 1]] * -rd[hit]).sum(-1) > 0).mean()
    check("normals face the viewer", facing > 0.95, f"{facing * 100:.1f}% of hit normals point back along the ray")

    # 10. the shader's own hit mask agrees with the numpy tracer
    if use_gl:
        tmp = tempfile.mkdtemp()
        src = open(FRAG).read().replace("#define MASK_ONLY 0", "#define MASK_ONLY 1")
        fm = os.path.join(tmp, "mask.frag")
        open(fm, "w").write(src)
        png = os.path.join(tmp, "mask.png")
        r = subprocess.run(["node", os.path.join(HERE, "render.mjs"), fm, "--out", png, "--size", "96x96",
                            "--time", "2"], capture_output=True, text=True)
        if r.returncode != 0:
            check("shader mask vs numpy", False, "render failed: " + r.stderr[-300:])
        else:
            from PIL import Image
            gl = np.asarray(Image.open(png).convert("L"))[::-1] > 127  # GL rows start at the bottom
            agree = (gl.ravel() == hit).mean()
            check("shader mask vs numpy", agree > 0.97,
                  f"96x96 hit mask: shader {gl.mean() * 100:.1f}% hits, numpy {hit.mean() * 100:.1f}%, pixels agree "
                  f"{agree * 100:.2f}%")
    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
