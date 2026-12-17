#!/usr/bin/env python3
"""Particle life (Ventrella's "Clusters" idea): typed particles push and pull each other through a
species-by-species attraction matrix that need not be symmetric, so Newton's third law is broken and
clusters chase, orbit and divide. numpy only, periodic (torus) world.

Force between particle i (species a) and j (species b) at distance d, with r = d / rmax:
  r < beta        f = r / beta - 1                       (universal short-range repulsion, -1 at contact)
  beta <= r < 1   f = M[a, b] * (1 - |2r - 1 - beta| / (1 - beta))   (tent peaking at M[a, b] at r = (1+beta)/2)
  r >= 1          f = 0
i is pushed along the unit vector towards j by f * rmax * force. Velocities decay with a half-life:
  v *= 0.5 ** (dt / half_life);  v += F * dt;  x += v * dt  (semi-implicit Euler, positions wrap).

  python3 particle_life.py --out particle_life.png          # 4 panels: kernel + matrix, 3 worlds with trails
  python3 particle_life.py --selftest                       # 10 checks
  python3 particle_life.py --species 6 --n 1500 --seed 7 --out world.png
"""
import argparse
import sys
import numpy as np
from PIL import Image, ImageDraw

PALETTE = np.array([(255, 90, 80), (255, 190, 60), (120, 220, 90), (70, 200, 230),
                    (150, 120, 255), (255, 110, 200), (230, 230, 230), (255, 140, 40)], float)


def kernel(r, a, beta=0.3):
    """Force (in units of rmax * force) at normalised distance r for matrix entry a."""
    r = np.asarray(r, float)
    a = np.broadcast_to(a, r.shape)
    rep = r / beta - 1
    tent = a * (1 - np.abs(2 * r - 1 - beta) / (1 - beta))
    return np.where(r < beta, rep, np.where(r < 1, tent, 0.0))


class World:
    def __init__(self, n=900, species=5, M=None, size=1.0, rmax=0.1, beta=0.3, force=10.0,
                 half_life=0.04, dt=0.01, seed=0, x=None, kind=None):
        self.rng = np.random.default_rng(seed)
        self.size, self.rmax, self.beta, self.force = size, rmax, beta, force
        self.half_life, self.dt = half_life, dt
        self.M = self.rng.uniform(-1, 1, (species, species)) if M is None else np.asarray(M, float)
        self.k = len(self.M)
        self.x = self.rng.uniform(0, size, (n, 2)) if x is None else np.array(x, float)
        self.v = np.zeros_like(self.x)
        self.kind = self.rng.integers(0, self.k, len(self.x)) if kind is None else np.asarray(kind)

    def accel(self):
        """Sum of pair forces, in chunks of rows (O(n^2), fine up to a few thousand particles)."""
        x, L, b = self.x, self.size, self.beta
        acc = np.zeros_like(x)
        for s in range(0, len(x), 256):
            e = min(s + 256, len(x))
            dx = x[None, :, 0] - x[s:e, None, 0]             # vector from i to j
            dy = x[None, :, 1] - x[s:e, None, 1]
            dx -= L * np.round(dx / L)                       # shortest way round the torus
            dy -= L * np.round(dy / L)
            dist = np.sqrt(dx * dx + dy * dy)
            r = dist / self.rmax
            a = self.M[self.kind[s:e, None], self.kind[None, :]]
            f = np.where(r < b, r / b - 1, a * np.maximum(1 - np.abs(2 * r - 1 - b) / (1 - b), 0))
            idx = np.arange(s, e)
            dist[idx - s, idx] = np.inf                      # no self force
            g = f / np.maximum(dist, 1e-300)
            g[dist == 0] = 0.0
            acc[s:e, 0] = (g * dx).sum(1)
            acc[s:e, 1] = (g * dy).sum(1)
        return acc * self.rmax * self.force

    def step(self, n=1):
        for _ in range(n):
            self.v *= 0.5 ** (self.dt / self.half_life)
            self.v += self.accel() * self.dt
            self.x = (self.x + self.v * self.dt) % self.size
        return self

# ---------------------------------------------------------------- measures


def nn_dist(x, L=1.0):
    d = x[None] - x[:, None]
    d -= L * np.round(d / L)
    D = np.hypot(d[..., 0], d[..., 1])
    np.fill_diagonal(D, np.inf)
    return D.min(1), D


def clark_evans(x, L=1.0):
    """Mean nearest-neighbour distance over its value for random points (1 random, <1 clumped, >1 even)."""
    nn, _ = nn_dist(x, L)
    return float(nn.mean() / (0.5 * L / np.sqrt(len(x))))


def same_kind_share(x, kind, radius, L=1.0):
    """Share of neighbours within radius that are of the same species."""
    _, D = nn_dist(x, L)
    near = D < radius
    same = (kind[:, None] == kind[None, :]) & near
    return float(same.sum() / max(near.sum(), 1))

# ---------------------------------------------------------------- render


def draw_world(w, trail_steps=40, px=300):
    img = np.zeros((px, px, 3))
    for t in range(trail_steps):
        w.step()
        ij = np.clip((w.x / w.size * px).astype(int), 0, px - 1)
        fade = 0.15 + 0.85 * (t + 1) / trail_steps
        np.maximum.at(img, (ij[:, 1], ij[:, 0]), PALETTE[w.kind % len(PALETTE)] * fade * 0.6)
    ij = np.clip((w.x / w.size * px).astype(int), 0, px - 1)
    for dy in (0, 1):
        for dx in (0, 1):
            yy, xx = np.clip(ij[:, 1] + dy, 0, px - 1), np.clip(ij[:, 0] + dx, 0, px - 1)
            img[yy, xx] = PALETTE[w.kind % len(PALETTE)]
    return Image.fromarray(img.astype(np.uint8))


def render(out, species=5, n=700, seed=None):
    P = 300
    canvas = Image.new("RGB", (4 * P + 5 * 8, P + 60), (12, 12, 18))
    dr = ImageDraw.Draw(canvas)
    seeds = [seed] * 3 if seed is not None else [11, 23, 42]
    worlds = []
    for i, s in enumerate(seeds):
        w = World(n=n, species=species, seed=s + i if seed is not None else s)
        w.step(300)
        worlds.append(w)
    # panel 0: kernel curves and the first world's matrix
    x0 = 8
    dr.text((x0, 8), "force vs distance, matrix", fill=(230, 230, 230))
    box = (x0 + 10, 40, x0 + P - 10, 150)
    dr.rectangle(box, outline=(60, 60, 70))
    zy = box[1] + (box[3] - box[1]) // 2
    dr.line((box[0], zy, box[2], zy), fill=(60, 60, 70))
    rr = np.linspace(0, 1.1, 200)
    for a, col in ((1, (120, 220, 90)), (0.4, (120, 160, 120)), (-0.6, (255, 90, 80))):
        f = kernel(rr, a)
        pts = [(box[0] + (box[2] - box[0]) * u / 1.1, zy - f_ * (box[3] - box[1]) / 2.2) for u, f_ in zip(rr, f)]
        dr.line(pts, fill=col, width=2)
    for u, lab in ((0, "0"), (0.3, "beta"), (1.0, "rmax")):
        dr.text((box[0] + (box[2] - box[0]) * u / 1.1 - 4, box[3] + 4), lab, fill=(160, 160, 175))
    dr.text((box[0], box[3] + 18), "a = 1 (green), 0.4, -0.6 (red)", fill=(160, 160, 175))
    M = worlds[0].M
    cell = min(22, 130 // (M.shape[0] + 1))
    my = 186
    for a in range(M.shape[0]):
        dr.rectangle((x0 + 10 + (a + 1) * cell + 2, my + 2, x0 + 10 + (a + 2) * cell - 2, my + cell - 2),
                     fill=tuple(PALETTE[a].astype(int)))
        dr.rectangle((x0 + 12, my + (a + 1) * cell + 2, x0 + 8 + cell, my + (a + 2) * cell - 2),
                     fill=tuple(PALETTE[a].astype(int)))
        for b in range(M.shape[1]):
            v = M[a, b]
            c = (int(40 + 200 * max(v, 0)), int(40 + 60 * abs(v)), int(40 + 200 * max(-v, 0)))
            dr.rectangle((x0 + 10 + (b + 1) * cell, my + (a + 1) * cell,
                          x0 + 10 + (b + 2) * cell - 1, my + (a + 2) * cell - 1), fill=c)
    dr.text((x0, P + 38), "row pushed by column: orange pull, blue push", fill=(160, 160, 175))
    for i, w in enumerate(worlds):
        x0 = 8 + (i + 1) * (P + 8)
        canvas.paste(draw_world(w, px=P), (x0, 30))
        dr.text((x0, 8), f"random matrix, seed {seeds[i] if seed is None else seed + i}", fill=(230, 230, 230))
        dr.text((x0, P + 38), f"{len(w.x)} particles, {w.k} species, 340 steps", fill=(160, 160, 175))
    canvas.save(out)

# ---------------------------------------------------------------- self-test


def selftest():
    res = []

    def check(name, ok, detail):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    # 1. kernel shape
    b = 0.3
    vals = kernel(np.array([0, b, (1 + b) / 2, 1, 1.2]), 0.7)
    rr = np.linspace(0, 1, 100001)
    jump = np.abs(np.diff(kernel(rr, 0.7))).max()
    check("kernel", np.allclose(vals, [-1, 0, 0.7, 0, 0]) and jump < 1e-4,
          f"f(0, beta, (1+beta)/2, 1, 1.2) = {np.round(vals, 6).tolist()} for a = 0.7; largest step {jump:.1e} (continuous)")

    # 2. chunked torus forces equal a plain double loop
    w = World(n=60, species=3, seed=1)
    a1 = w.accel()
    a2 = np.zeros_like(a1)
    for i in range(60):
        for j in range(60):
            if i != j:
                d = w.x[j] - w.x[i]
                d -= np.round(d)
                dist = np.hypot(*d)
                a2[i] += kernel(dist / w.rmax, w.M[w.kind[i], w.kind[j]]) * d / dist
    a2 *= w.rmax * w.force
    err = np.abs(a1 - a2).max()
    check("forces", err < 1e-10, f"vectorised forces vs a double loop on 60 particles: max error {err:.1e}")

    # 3. symmetric matrix: Newton's third law holds, total momentum stays 0
    S = np.random.default_rng(2).uniform(-1, 1, (4, 4))
    S = (S + S.T) / 2
    w = World(n=400, M=S, seed=3)
    w.v = np.random.default_rng(4).normal(0, 0.05, w.x.shape)
    w.v -= w.v.mean(0)
    w.step(200)
    p_sym = np.abs(w.v.sum(0)).max()
    # 4. asymmetric matrix breaks it
    w2 = World(n=400, M=np.random.default_rng(2).uniform(-1, 1, (4, 4)), seed=3)
    w2.step(200)
    p_asym = np.abs(w2.v.sum(0)).max()
    speed = np.hypot(*w2.v.T).mean()
    check("third law (symmetric)", p_sym < 1e-10,
          f"total momentum after 200 steps with a symmetric matrix: {p_sym:.1e}")
    check("third law broken (asymmetric)", p_asym > 1e-3,
          f"total momentum after 200 steps with an asymmetric matrix: {p_asym:.3f} (mean particle speed {speed:.3f})")

    # 5. a chaser pair: red pulled toward blue, blue pushed away by red -> the pair travels at steady speed
    M = np.array([[0.0, 1.0], [-1.0, 0.0]])
    w = World(n=2, M=M, x=[[0.5, 0.5], [0.56, 0.5]], kind=[0, 1], seed=0)
    track = []
    for _ in range(300):
        w.step()
        track.append(w.x.copy())
    tr = np.array(track)
    sep = np.hypot(*(((tr[:, 1] - tr[:, 0] + 0.5) % 1) - 0.5).T)
    vel = np.hypot(*w.v.T)
    k = 0.5 ** (w.dt / w.half_life)                          # steady state of v = k v + F dt
    pred = float(kernel(sep[-1] / w.rmax, 1.0)) * w.rmax * w.force * w.dt / (1 - k)
    check("chaser pair", np.ptp(sep[150:]) < 1e-6 and abs(vel[0] - pred) < 1e-6 and abs(vel[0] - vel[1]) < 1e-9,
          f"separation stays {sep[-1] / w.rmax:.4f} rmax (spread {np.ptp(sep[150:]):.1e}); both move at "
          f"{vel[0]:.6f} units/time, predicted F dt / (1 - friction) = {pred:.6f}; no outside force acts")

    # 6. friction half-life
    w = World(n=1, M=[[0]], x=[[0.5, 0.5]], kind=[0], half_life=0.05, dt=0.01)
    w.v[:] = [1.0, 0.0]
    w.step(5)
    check("half-life", abs(w.v[0, 0] - 0.5) < 1e-12, f"a lone particle's speed after one half-life: {w.v[0, 0]:.12f}")

    # 7. pure self-attraction clumps; pure self-repulsion spreads evenly when sparse but, when dense,
    #    collapses into tight clumps (a "cluster crystal": the tent has zero force at beta)
    ce_rand = clark_evans(np.random.default_rng(5).uniform(0, 1, (500, 2)))
    ca = clark_evans(World(n=500, M=[[1.0]], seed=5).step(300).x)
    cs = clark_evans(World(n=100, M=[[-1.0]], seed=5).step(300).x)
    cd = clark_evans(World(n=500, M=[[-1.0]], seed=5).step(300).x)
    check("clump vs spread", ca < 0.8 and cs > 1.3 and cd < 0.6 and abs(ce_rand - 1) < 0.1,
          f"Clark-Evans ratio (1 = random): random points {ce_rand:.2f}; M = +1, 500 particles {ca:.2f} (clumped); "
          f"M = -1, 100 particles {cs:.2f} (even), 500 particles {cd:.2f} (clumped again)")

    # 8. like attracts like: positive diagonal, negative off-diagonal -> species sort into their own clusters
    Mi = np.full((3, 3), -0.5) + 1.5 * np.eye(3)
    w = World(n=600, M=Mi, seed=6)
    before = same_kind_share(w.x, w.kind, 0.05)
    w.step(400)
    after = same_kind_share(w.x, w.kind, 0.05)
    check("species sort", before < 0.45 and after > 0.9,
          f"share of neighbours within 0.05 of the same species: {before:.2f} at start, {after:.2f} after 400 steps")

    # 9. moving the whole world on the torus commutes with simulation
    wa = World(n=300, seed=7)
    wb = World(n=300, seed=7)
    shift = np.array([0.37, 0.81])
    wb.x = (wb.x + shift) % 1
    wa.step(50)
    wb.step(50)
    d = (wb.x - wa.x - shift + 0.5) % 1 - 0.5
    check("torus symmetry", np.abs(d).max() < 1e-9, f"world shifted by (0.37, 0.81): positions after 50 steps differ by {np.abs(d).max():.1e}")

    # 10. time step: halving dt changes the outcome of a short run only a little; seeds repeat
    wa = World(n=200, seed=8, dt=0.01).step(20)
    wb = World(n=200, seed=8, dt=0.005).step(40)
    wc = World(n=200, seed=8, dt=0.01).step(20)
    dd = np.abs((wb.x - wa.x + 0.5) % 1 - 0.5).max()
    moved = np.abs((wa.x - World(n=200, seed=8).x + 0.5) % 1 - 0.5).max()
    check("time step", dd < 0.2 * moved and np.array_equal(wa.x, wc.x),
          f"dt 0.01 vs 0.005 over 0.2 time units: positions differ by {dd:.4f} while particles moved up to "
          f"{moved:.4f}; same seed bit-identical")

    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="particle_life.png")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--species", type=int, default=5)
    ap.add_argument("--n", type=int, default=700)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.species, a.n, a.seed)
    print("wrote", a.out)
