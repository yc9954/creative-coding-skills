#!/usr/bin/env python3
"""Compare smoothing filters for jittery tracking data (landmarks, blob centroids).

Usage: smoothing_test.py [--noise 3.0] [--seed 1]
Ground truth: a hand that rests (2 s), moves fast (2 s), rests (2 s), at 30 fps; measured = truth + N(0, noise) px.
For each filter prints: RMSE vs truth while resting (= residual jitter) and while moving (= lag error).
Exit 1 unless One Euro beats raw at rest AND beats the equally-smooth EMA while moving.
"""
import argparse, math, sys
import numpy as np
from track_blobs import OneEuro

FPS = 30


def truth_path():
    t = np.arange(6 * FPS) / FPS
    x = np.where(t < 2, 200, np.where(t < 4, 200 + 240 * (1 - np.cos(np.pi * (t - 2) / 2)) / 2, 440))
    return t, x.astype(float)


def ema(xs, a):
    y, out = xs[0], []
    for v in xs:
        y += a * (v - y); out.append(y)
    return np.array(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--noise", type=float, default=3.0); ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    t, x = truth_path(); meas = x + rng.normal(0, a.noise, len(x))
    rest = ((t > 0.5) & (t < 2)) | (t > 4.5); move = (t >= 2) & (t < 4)
    f = OneEuro(FPS, mincutoff=0.5, beta=0.05)
    euro = np.array([f(v) for v in meas])
    # EMA with the same smoothing as One Euro uses at rest (cutoff 0.5 Hz)
    a_rest = 1 / (1 + FPS / (2 * math.pi * 0.5))
    cands = {"raw": meas, "ema_a=0.5": ema(meas, 0.5), f"ema_a={a_rest:.3f}": ema(meas, a_rest), "one_euro(0.5,0.05)": euro}
    rmse = lambda y, m: float(np.sqrt(np.mean((y[m] - x[m]) ** 2)))
    print(f"{'filter':<20} {'rest RMSE px':>12} {'moving RMSE px':>15}")
    res = {}
    for k, y in cands.items():
        res[k] = (rmse(y, rest), rmse(y, move)); print(f"{k:<20} {res[k][0]:12.2f} {res[k][1]:15.2f}")
    e, slow, raw = res["one_euro(0.5,0.05)"], res[f"ema_a={a_rest:.3f}"], res["raw"]
    ok = e[0] < 0.5 * raw[0] and e[1] < 0.5 * slow[1]
    print("PASS" if ok else "FAIL", "- one euro: smooth at rest, little lag when moving")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
