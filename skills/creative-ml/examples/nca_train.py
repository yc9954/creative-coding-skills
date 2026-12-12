"""Train a tiny Neural CA (numpy, CPU) to grow + regenerate a procedural flower, then test it.
Usage: python3 nca_train.py <outdir> [--iters 900]
Writes nca_growth.png, nca_weights.npz, nca_report.json. Deterministic for a fixed seed + thread count."""
import argparse, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nca

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--iters", type=int, default=900); ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
N, C, HID = 24, 12, 48


def flower(n=N):
    """RGBA target (premultiplied), 5 petals around a yellow core, ~16 px wide."""
    y, x = (np.mgrid[0:n, 0:n] - (n - 1) / 2) / 7.5
    r, th = np.hypot(x, y), np.arctan2(y, x)
    petal = r < 0.62 + 0.38 * np.cos(5 * th)
    core = r < 0.38
    a_ = (petal | core).astype(np.float32)
    rgb = np.where(core[..., None], [[[1.0, 0.8, 0.1]]], [[[0.85, 0.2, 0.45]]]).transpose(2, 0, 1)
    return np.concatenate([rgb * a_, a_[None]], 0).astype(np.float32)


def damage(s, rng):
    y, x = np.mgrid[0:N, 0:N]
    cy, cx = rng.integers(6, N - 6, 2); rad = rng.integers(3, 6)
    s[:, :, (y - cy) ** 2 + (x - cx) ** 2 < rad ** 2] = 0
    return s


target = flower()
rng = np.random.default_rng(a.seed)
P = nca.init_params(C, HID, a.seed)
m = {k: np.zeros_like(v) for k, v in P.items()}; v2 = {k: np.zeros_like(v) for k, v in P.items()}
pool = nca.seed_state(128, C, N, N)
losses = []
for it in range(1, a.iters + 1):
    idx = rng.choice(len(pool), 8, replace=False)
    batch = pool[idx].copy()
    err = np.mean((batch[:, :4] - target) ** 2, axis=(1, 2, 3))
    order = np.argsort(err)[::-1]
    batch[order[0]] = nca.seed_state(1, C, N, N)[0]              # worst sample -> fresh seed
    if it > a.iters // 3:
        for j in order[-2:]:                                       # best samples -> damaged
            batch[j:j + 1] = damage(batch[j:j + 1], rng)
    loss, G, out, _ = nca.loss_and_grad(P, batch, target[None], int(rng.integers(24, 41)), rng)
    lr = 2e-3 if it < 0.6 * a.iters else 5e-4
    for k in P:                                                    # per-variable grad norm + Adam
        g = G[k] / (np.linalg.norm(G[k]) + 1e-8)
        m[k] = 0.9 * m[k] + 0.1 * g; v2[k] = 0.999 * v2[k] + 0.001 * g * g
        P[k] -= lr * (m[k] / (1 - 0.9 ** it)) / (np.sqrt(v2[k] / (1 - 0.999 ** it)) + 1e-8)
    pool[idx] = out
    losses.append(loss)
    if it % 100 == 0:
        print(f"iter {it:4d} loss {np.mean(losses[-100:]):.5f}", flush=True)
np.savez(os.path.join(a.out, "nca_weights.npz"), **P)

# ---- evaluation: grow 96 steps, damage, regrow, long-run stability
ev = np.random.default_rng(123)
L = lambda s: float(np.mean((s[:, :4] - target) ** 2))
frames, s = [], nca.seed_state(1, C, N, N)
for t in range(1, 97):
    s = nca.step(P, s, ev)
    if t in (8, 16, 32, 64, 96): frames.append(s.copy())
grown = L(s)
s = damage(s, np.random.default_rng(5)); damaged = L(s); frames.append(s.copy())
for t in range(1, 97):
    s = nca.step(P, s, ev)
    if t in (24, 96): frames.append(s.copy())
recovered = L(s)
s = nca.run(P, s, 304, ev); long_run = L(s); frames.append(s.copy())
empty = float(np.mean(target ** 2))
rep = dict(iters=a.iters, loss_first100=float(np.mean(losses[:100])), loss_last100=float(np.mean(losses[-100:])),
           grown_mse=grown, damaged_mse=damaged, recovered_mse=recovered, after_500_steps_mse=long_run,
           empty_canvas_mse=empty, params=int(sum(p.size for p in P.values())))
json.dump(rep, open(os.path.join(a.out, "nca_report.json"), "w"), indent=1)
print(json.dumps(rep))

# ---- contact strip: target | growth 8..96 | damaged | +24 | +96 | +400, on white, 8x upscale
def rgb(s4):
    rgba = np.clip(s4[:4], 0, 1); return np.clip(1 - rgba[3:4] + rgba[:3], 0, 1).transpose(1, 2, 0)
tiles = [rgb(target)] + [rgb(f[0]) for f in frames]
pad = np.ones((N, 2, 3))
strip = np.concatenate(sum([[t, pad] for t in tiles], [])[:-1], 1)
Image.fromarray((strip * 255).astype(np.uint8)).resize((strip.shape[1] * 8, N * 8), Image.NEAREST) \
    .save(os.path.join(a.out, "nca_growth.png"))
