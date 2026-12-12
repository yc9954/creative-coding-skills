#!/usr/bin/env python3
"""Boids (Reynolds 1987) as a particle system with steering forces (Nature of Code style):
steer = desired_velocity - velocity, limited by max_force.  Separation + alignment + cohesion, plus a
soft 'leash' toward the centre and a little wander noise.  The last frames are drawn as trails coloured by heading.
python3 boids.py --seed 5 --out boids.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw


def limit(v, m):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.where(n > m, v / (n + 1e-9) * m, v)


def set_mag(v, m):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9) * m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default="boids.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--steps", type=int, default=600)
    ap.add_argument("--trail", type=int, default=260)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    W = float(a.size)
    max_speed, max_force = 3.2, 0.08
    r_sep, r_nb = 18.0, 55.0                    # separation radius < neighbour radius
    w_sep, w_ali, w_coh = 1.6, 1.0, 0.9         # classic weighting: separation slightly dominant
    P = rng.uniform(0.2 * W, 0.8 * W, (a.n, 2))
    V = set_mag(rng.normal(0, 1, (a.n, 2)), max_speed)
    hist = []
    for t in range(a.steps):
        D = P[:, None, :] - P[None, :, :]                       # all pairs (fine for < ~2000 boids)
        d = np.linalg.norm(D, axis=-1) + np.eye(a.n) * 1e9
        nb = d < r_nb
        cnt = nb.sum(1, keepdims=True)
        has = cnt[:, 0] > 0
        # separation: average of (away / distance), weighted by closeness
        close = d < r_sep
        away = (D / d[..., None] ** 2 * close[..., None]).sum(1)
        sep = np.where(close.any(1, keepdims=True), limit(set_mag(away, max_speed) - V, max_force), 0)
        # alignment: steer toward neighbours' mean velocity
        mean_v = (nb[..., None] * V[None]).sum(1) / np.maximum(cnt, 1)
        ali = np.where(has[:, None], limit(set_mag(mean_v, max_speed) - V, max_force), 0)
        # cohesion: seek neighbours' centre of mass
        centre = (nb[..., None] * P[None]).sum(1) / np.maximum(cnt, 1)
        coh = np.where(has[:, None], limit(set_mag(centre - P, max_speed) - V, max_force), 0)
        # soft leash: beyond 30% of the width from the centre, seek the centre (keeps the flock framed)
        to_c = W / 2 - P
        far = np.linalg.norm(to_c, axis=1, keepdims=True) > 0.30 * W
        leash = np.where(far, limit(set_mag(to_c, max_speed) - V, max_force * 0.6), 0)
        acc = w_sep * sep + w_ali * ali + w_coh * coh + leash + rng.normal(0, 0.01, V.shape)  # + wander
        V = limit(V + acc, max_speed)
        P = P + V
        if t >= a.steps - a.trail:
            hist.append((P.copy(), V.copy()))

    S = 2
    img = Image.new("RGB", (a.size * S, a.size * S), (12, 14, 22))
    dr = ImageDraw.Draw(img)
    for k in range(1, len(hist)):
        fade = k / len(hist)                                   # older segments darker
        (P0, _), (P1, V1) = hist[k - 1], hist[k]
        ang = np.arctan2(V1[:, 1], V1[:, 0]) / (2 * np.pi)
        col = 0.5 + 0.5 * np.cos(2 * np.pi * (ang[:, None] + np.array([0.0, 0.33, 0.67])))  # IQ palette #1
        col = (0.25 + 0.75 * col) * (0.15 + 0.85 * fade ** 1.5) * 255
        for i in range(a.n):
            dr.line([tuple(P0[i] * S), tuple(P1[i] * S)], fill=tuple(int(c) for c in col[i]), width=S)
    Pf, Vf = hist[-1]
    for p, v in zip(Pf * S, Vf):                               # heads: small bright triangles
        u = v / (np.linalg.norm(v) + 1e-9)
        q = np.array([-u[1], u[0]])
        tri = [tuple(p + u * 6), tuple(p - u * 3 + q * 2.5), tuple(p - u * 3 - q * 2.5)]
        dr.polygon(tri, fill=(246, 240, 228))
    img.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"{a.n} boids x {a.steps} steps -> wrote {a.out}")


if __name__ == "__main__":
    main()
