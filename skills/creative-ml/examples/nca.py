"""Neural Cellular Automata in pure numpy (after Mordvintsev et al., distill.pub/2020/growing-ca).
Forward pass + hand-written backprop-through-time, so it trains on a CPU without torch.
State: (B, C, H, W) float32, channels = RGBA + hidden. Grid wraps around (circular padding)."""
import numpy as np

SOBEL_X = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], np.float32) / 8.0
SOBEL_Y = SOBEL_X.T.copy()


def conv(x, k, transpose=False):
    """3x3 cross-correlation with wrap padding on the last two axes (transpose=True: adjoint)."""
    H, W = x.shape[-2:]
    xp = np.pad(x, [(0, 0)] * (x.ndim - 2) + [(1, 1), (1, 1)], mode="wrap")
    out = np.zeros_like(x)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            w = k[a + 1, b + 1]
            if w:
                da, db = (-a, -b) if transpose else (a, b)
                out += w * xp[..., 1 + da:1 + da + H, 1 + db:1 + db + W]
    return out


def maxpool3(x):
    H, W = x.shape[-2:]
    xp = np.pad(x, [(0, 0)] * (x.ndim - 2) + [(1, 1), (1, 1)], mode="wrap")
    out = x.copy()
    for a in range(3):
        for b in range(3):
            np.maximum(out, xp[..., a:a + H, b:b + W], out=out)
    return out


def init_params(C=12, hidden=64, seed=0):
    rng = np.random.default_rng(seed)
    W1 = (rng.standard_normal((hidden, 3 * C)) / np.sqrt(3 * C)).astype(np.float32)
    return {"W1": W1, "b1": np.zeros((hidden, 1), np.float32),
            "W2": np.zeros((C, hidden), np.float32)}       # zero init: starts as "do nothing"


def seed_state(B, C, H, W):
    s = np.zeros((B, C, H, W), np.float32)
    s[:, 3:, H // 2, W // 2] = 1.0                         # one live cell, alpha + hidden = 1
    return s


def step(P, s, rng, fire_rate=0.5, cache=None):
    B, C, H, W = s.shape
    pre = maxpool3(s[:, 3:4]) > 0.1
    p = np.concatenate([s, conv(s, SOBEL_X), conv(s, SOBEL_Y)], 1).reshape(B, 3 * C, H * W)
    z = P["W1"] @ p + P["b1"]
    h = np.maximum(z, 0)
    ds = (P["W2"] @ h).reshape(B, C, H, W)
    m = (rng.random((B, 1, H, W)) < fire_rate).astype(np.float32)   # stochastic (asynchronous) update
    s2 = s + ds * m
    life = (pre & (maxpool3(s2[:, 3:4]) > 0.1)).astype(np.float32)  # alive masking
    if cache is not None:
        cache.append((p, h, m, life))
    return s2 * life


def backward_step(P, G, g, cache_item, shape):
    """g = dL/d(s_out). Accumulates parameter grads in G, returns dL/d(s_in)."""
    p, h, m, life = cache_item
    B, C, H, W = shape
    g = g * life
    gds = (g * m).reshape(B, C, H * W)
    G["W2"] += (gds @ h.transpose(0, 2, 1)).sum(0)
    gh = (P["W2"].T @ gds) * (h > 0)
    G["W1"] += (gh @ p.transpose(0, 2, 1)).sum(0)
    G["b1"] += gh.sum(axis=(0, 2))[:, None]
    gp = (P["W1"].T @ gh).reshape(B, 3 * C, H, W)
    return g + gp[:, :C] + conv(gp[:, C:2 * C], SOBEL_X, True) + conv(gp[:, 2 * C:], SOBEL_Y, True)


def run(P, s, n, rng, cache=None):
    for _ in range(n):
        s = step(P, s, rng, cache=cache)
    return s


def loss_and_grad(P, s0, target, n, rng):
    cache = []
    s = run(P, s0, n, rng, cache)
    diff = s[:, :4] - target
    B = s.shape[0]
    loss = float(np.mean(diff ** 2))
    g = np.zeros_like(s)
    g[:, :4] = 2 * diff / diff.size
    G = {k: np.zeros_like(v) for k, v in P.items()}
    for item in reversed(cache):
        g = backward_step(P, G, g, item, s.shape)
    per_sample = np.mean(diff.reshape(B, -1) ** 2, axis=1)
    return loss, G, s, per_sample


def grad_check(seed=1):
    """Compare backprop against central finite differences on a tiny float64 problem."""
    rng0 = np.random.default_rng(seed)
    P = {k: v.astype(np.float64) for k, v in init_params(C=6, hidden=8, seed=seed).items()}
    P["W2"] = rng0.standard_normal(P["W2"].shape) * 0.1
    s0 = seed_state(2, 6, 8, 8).astype(np.float64)
    tgt = rng0.random((2, 4, 8, 8))
    f = lambda: loss_and_grad(P, s0, tgt, 4, np.random.default_rng(7))[0]
    _, G, _, _ = loss_and_grad(P, s0, tgt, 4, np.random.default_rng(7))
    worst = 0.0
    for k in ("W1", "W2", "b1"):
        for idx in [tuple(rng0.integers(0, d) for d in P[k].shape) for _ in range(6)]:
            old = P[k][idx]; eps = 1e-6
            P[k][idx] = old + eps; lp = f()
            P[k][idx] = old - eps; lm = f()
            P[k][idx] = old
            num = (lp - lm) / (2 * eps)
            worst = max(worst, abs(num - G[k][idx]) / max(1e-8, abs(num) + abs(G[k][idx])))
    return worst
