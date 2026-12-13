"""py5 (Processing for CPython) in module mode: a seeded flow-field still.

numpy builds a smooth colour wash that py5 turns into a Py5Image
(create_image_from_numpy), then Processing's own noise() steers ink lines
over it. Same seed -> same PNG.

    python flow_field.py out.png [--seed 7]

Needs Java 17+ (non-headless JVM) and, on a server, a display: xvfb-run -a python flow_field.py out.png
"""
import argparse
import numpy as np
import py5

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--seed", type=int, default=7)
args = ap.parse_args()

P = dict(w=800, h=800, lines=900, steps=140, step_len=2.2, scale=0.0035,
         margin=60, ink=(24, 28, 40), paper=((244, 236, 220), (226, 214, 236)))


def wash(w, h, seed):
    """Vertical two-colour gradient plus a few low-frequency waves, uint8 RGB."""
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    a, b = (np.array(c, float) for c in P["paper"])
    t = y + 0.06 * np.sin(2 * np.pi * (x * rng.uniform(1, 3) + rng.uniform()))
    t = np.clip(t, 0, 1)[..., None]
    return (a * (1 - t) + b * t).astype(np.uint8)


def settings():
    py5.size(P["w"], P["h"])
    py5.pixel_density(1)


def setup():
    py5.random_seed(args.seed)
    py5.noise_seed(args.seed)
    py5.image(py5.create_image_from_numpy(wash(P["w"], P["h"], args.seed), "RGB"), 0, 0)
    py5.no_fill()
    py5.stroke_cap(py5.ROUND)
    m = P["margin"]
    for i in range(P["lines"]):
        x, y = py5.random(m, P["w"] - m), py5.random(m, P["h"] - m)
        py5.stroke(*P["ink"], py5.random(40, 140))
        py5.stroke_weight(py5.random(0.6, 1.8))
        py5.begin_shape()
        for _ in range(P["steps"]):
            py5.vertex(x, y)
            ang = py5.noise(x * P["scale"], y * P["scale"]) * py5.TWO_PI * 2
            x += np.cos(ang) * P["step_len"]
            y += np.sin(ang) * P["step_len"]
            if not (m <= x <= P["w"] - m and m <= y <= P["h"] - m):
                break
        py5.end_shape()
    py5.save_frame(args.out)
    py5.exit_sketch()


py5.run_sketch(block=True)
