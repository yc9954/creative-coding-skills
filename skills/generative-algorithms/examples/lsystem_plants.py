#!/usr/bin/env python3
"""Stochastic bracketed L-system plants drawn with a turtle (Prusinkiewicz & Lindenmayer, ABOP).
Branch depth drives stroke width and colour; angle/length jitter keeps plants from looking cloned.
python3 lsystem_plants.py --seed 4 --out plants.png"""
import argparse
import math
import numpy as np
from PIL import Image, ImageDraw

# symbol -> list of (probability, replacement).  F: forward+draw, +/-: turn, [ ]: push/pop state
RULES = {
    "X": [(0.40, "F+[[X]-X]-F[-FX]+X"),          # ABOP fig 1.24f fractal plant
          (0.30, "F-[[X]+X]+F[+FX]-X"),          # mirrored variant
          (0.30, "F[+X]F[-X]+X")],               # sparser variant
    "F": [(0.85, "FF"), (0.15, "F")],             # uneven internode growth
}


def rewrite(axiom, rules, n, rng):
    s = axiom
    for _ in range(n):
        out = []
        for ch in s:
            if ch in rules:
                probs, reps = zip(*rules[ch])
                out.append(reps[rng.choice(len(reps), p=np.array(probs) / sum(probs))])
            else:
                out.append(ch)
        s = "".join(out)
    return s


def turtle(s, angle_deg, step, rng, jitter=0.25):
    """Return segments (x0, y0, x1, y1, parent_index). Heading -90 deg = straight up (y down)."""
    x = y = 0.0
    h, parent, stack, segs = -90.0, -1, [], []
    for ch in s:
        if ch == "F":
            ln = step * (1 + rng.normal(0, 0.1))
            nx, ny = x + ln * math.cos(math.radians(h)), y + ln * math.sin(math.radians(h))
            segs.append((x, y, nx, ny, parent))
            x, y, parent = nx, ny, len(segs) - 1
        elif ch in "+-":
            h += (1 if ch == "+" else -1) * angle_deg * (1 + rng.normal(0, jitter))
        elif ch == "[":
            stack.append((x, y, h, parent))
        elif ch == "]":
            x, y, h, parent = stack.pop()
    return segs


def pipe_weights(segs):
    """Pipe model: a segment is as thick as the sqrt of the number of segments it supports."""
    load = np.ones(len(segs))
    for i in range(len(segs) - 1, -1, -1):        # children always come after parents
        p = segs[i][4]
        if p >= 0:
            load[p] += load[i]
    return np.sqrt(load / load.max())


def lerp(c0, c1, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c0, c1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--out", default="lsystem_plants.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--iterations", type=int, default=6)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    S = 2
    W = a.size * S
    # vertical background gradient (sky) + ground band
    top, bot = np.array([236, 230, 214]), np.array([214, 196, 170])
    t = np.linspace(0, 1, W)[:, None, None]
    bg = (top * (1 - t) + bot * t).astype(np.uint8).repeat(W, axis=1)
    img = Image.fromarray(bg)
    dr = ImageDraw.Draw(img)
    ground = int(W * 0.90)
    dr.rectangle([0, ground, W, W], fill=(92, 78, 64))
    sun = (W * rng.uniform(0.25, 0.75), W * 0.30, W * 0.16)
    dr.ellipse([sun[0] - sun[2], sun[1] - sun[2], sun[0] + sun[2], sun[1] + sun[2]], fill=(226, 168, 120))

    n_plants = 4
    xs = np.linspace(0.18, 0.82, n_plants) * W + rng.normal(0, 0.02 * W, n_plants)
    for i in rng.permutation(n_plants):                       # draw order random: overlaps vary
        s = rewrite("X", RULES, a.iterations, rng)
        segs = turtle(s, angle_deg=rng.uniform(20, 28), step=1.0, rng=rng)
        arr = np.array([sg[:4] for sg in segs])
        height = -arr[:, [1, 3]].min()
        target = W * rng.uniform(0.40, 0.78)                  # fit plant height to a target
        sc = target / height
        wgt = pipe_weights(segs)
        hue = rng.uniform(0, 1)
        tip = lerp((112, 140, 92), (196, 96, 84), hue)        # sage .. coral tips
        is_parent = np.zeros(len(segs), bool)
        is_parent[[sg[4] for sg in segs if sg[4] >= 0]] = True
        for j, (x0, y0, x1, y1, _) in enumerate(segs):
            u = 1 - wgt[j] ** 0.35                            # 0 at trunk, ->1 at twigs
            col = lerp((52, 40, 34), tip, u)
            w = max(1, int(S * 16 * wgt[j] + S * 0.6))
            p0, p1 = (xs[i] + x0 * sc, ground + y0 * sc), (xs[i] + x1 * sc, ground + y1 * sc)
            dr.line([p0, p1], fill=col, width=w)
            if w > 3:                                          # round joints on thick limbs
                r = w / 2
                dr.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)
            if not is_parent[j] and rng.random() < 0.35:      # blossoms on some tips
                r = S * rng.uniform(1.5, 3.5)
                dr.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=lerp(tip, (250, 240, 225), 0.35))
    img.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
