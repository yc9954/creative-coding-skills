"""Tiny dense autoencoder in pure numpy, trained on procedurally drawn shapes (circle / square / triangle).
Shows: reconstruction loss going down, held-out loss, and decoding an interpolation through the latent space.
Usage: python3 autoencoder.py <outdir> [--epochs 60]  -> autoencoder.png, autoencoder_report.json"""
import argparse, json, os
import numpy as np
from PIL import Image, ImageDraw

S, LAT, HID = 24, 6, 128


def shapes(n, rng):
    X, kinds = np.zeros((n, S * S), np.float32), rng.integers(0, 3, n)
    for i, k in enumerate(kinds):
        im = Image.new("L", (S * 4, S * 4), 0); d = ImageDraw.Draw(im)   # draw 4x, downsample = antialias
        r = rng.uniform(4, 9) * 4; cx, cy = rng.uniform(r + 4, S * 4 - r - 4, 2)
        if k == 0: d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        elif k == 1: d.rectangle([cx - r, cy - r, cx + r, cy + r], fill=255)
        else: d.polygon([(cx, cy - r), (cx + r, cy + r * 0.8), (cx - r, cy + r * 0.8)], fill=255)
        X[i] = np.asarray(im.resize((S, S), Image.BOX), np.float32).ravel() / 255
    return X, kinds


def init(rng):
    sz = [S * S, HID, LAT, HID, S * S]
    return [[rng.standard_normal((a, b)).astype(np.float32) * np.sqrt(2 / a), np.zeros(b, np.float32)]
            for a, b in zip(sz[:-1], sz[1:])]


def forward(P, x):
    acts = [x]
    for i, (W, b) in enumerate(P):
        z = acts[-1] @ W + b
        acts.append(np.tanh(z) if i < 3 else 1 / (1 + np.exp(-z)))   # tanh hidden/latent, sigmoid pixels
    return acts


def decode(P, z):
    h = z
    for i, (W, b) in enumerate(P[2:]):
        h = h @ W + b
        h = np.tanh(h) if i == 0 else 1 / (1 + np.exp(-h))
    return h


def bce(y, x):
    y = np.clip(y, 1e-6, 1 - 1e-6); return float(-np.mean(x * np.log(y) + (1 - x) * np.log(1 - y)))


def train(P, X, epochs, rng, lr=2e-3, bs=64):
    m = [[np.zeros_like(p) for p in l] for l in P]; v = [[np.zeros_like(p) for p in l] for l in P]
    hist, t = [], 0
    for ep in range(epochs):
        for j in range(0, len(X), bs):
            x = X[j:j + bs]
            acts = forward(P, x); t += 1
            g = (acts[-1] - x) / x.size                      # dBCE/dz for sigmoid output
            for i in range(3, -1, -1):
                W, b = P[i]
                gW, gb = acts[i].T @ g, g.sum(0)
                if i > 0: g = (g @ W.T) * (1 - acts[i] ** 2)
                for k, gr in enumerate((gW, gb)):
                    m[i][k] = 0.9 * m[i][k] + 0.1 * gr; v[i][k] = 0.999 * v[i][k] + 0.001 * gr * gr
                    P[i][k] -= lr * (m[i][k] / (1 - 0.9 ** t)) / (np.sqrt(v[i][k] / (1 - 0.999 ** t)) + 1e-8)
        X = X[rng.permutation(len(X))]
        hist.append(bce(forward(P, X)[-1], X))
    return hist


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--epochs", type=int, default=60)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(3)
    Xtr, _ = shapes(3000, rng); Xte, kte = shapes(300, rng)
    P = init(rng)
    loss0 = bce(forward(P, Xte)[-1], Xte)
    hist = train(P, Xtr, a.epochs, rng)
    rec = forward(P, Xte)[-1]
    lat = forward(P, Xte)[2]
    ia, ib = int(np.where(kte == 0)[0][0]), int(np.where(kte == 1)[0][0])     # a circle and a square
    interp = decode(P, np.stack([(1 - t) * lat[ia] + t * lat[ib] for t in np.linspace(0, 1, 10)]))
    tile = lambda v: v.reshape(S, S)
    row1 = np.concatenate([tile(x) for x in Xte[:10]], 1)
    row2 = np.concatenate([tile(x) for x in rec[:10]], 1)
    row3 = np.concatenate([tile(x) for x in interp], 1)
    img = np.concatenate([row1, row2, row3], 0)
    Image.fromarray((img * 255).astype(np.uint8)).resize((img.shape[1] * 4, img.shape[0] * 4), Image.NEAREST) \
        .save(os.path.join(a.out, "autoencoder.png"))
    rep = {"epochs": a.epochs, "test_bce_untrained": loss0, "train_bce_epoch1": hist[0], "train_bce_final": hist[-1],
           "test_bce_final": bce(rec, Xte), "test_mse_final": float(np.mean((rec - Xte) ** 2)),
           "pixel_variance_baseline_mse": float(np.mean((Xte - Xtr.mean(0)) ** 2))}
    json.dump(rep, open(os.path.join(a.out, "autoencoder_report.json"), "w"), indent=1)
    print(json.dumps(rep))
