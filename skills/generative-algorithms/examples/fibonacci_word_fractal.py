"""Fibonacci word fractal (Monnerot-Dumaine): draw the Fibonacci word with the
odd-even rule and check the curve's properties numerically.

Fibonacci word: S1 = "1", S2 = "0", S(n) = S(n-1) + S(n-2), so the word begins
0100101001001... and |S(n)| = F(n).
Odd-even drawing rule (k counted from 1): step forward one unit; then if the
digit is 0, turn left when k is even and right when k is odd. A 1 goes straight.

Checks:
 1. word lengths are Fibonacci numbers, each word is a prefix of the next, the
    substitution 0->01, 1->0 gives the same word, and the density of 1s tends
    to 1/phi^2
 2. the curve never revisits a lattice point and never reuses an edge
 3. self-similarity: the end-to-end vector grows by 1+sqrt(2) (the silver
    ratio) every 3 orders
 4. box-counting dimension is near 3 ln(phi) / ln(1+sqrt(2)) = 1.6379
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PHI = (1 + 5 ** 0.5) / 2
SILVER = 1 + 2 ** 0.5
NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def fib_words(n):
    w = ["", "1", "0"]
    for i in range(3, n + 1):
        w.append(w[i - 1] + w[i - 2])
    return w


def curve(word):
    """Return vertex array (len(word)+1, 2) of integer lattice points."""
    dirs = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)])
    d = 0
    p = np.zeros(2, dtype=np.int64)
    pts = np.empty((len(word) + 1, 2), dtype=np.int64)
    pts[0] = p
    for k, c in enumerate(word, start=1):
        p = p + dirs[d]
        pts[k] = p
        if c == "0":
            d = (d + 1) % 4 if k % 2 == 0 else (d - 1) % 4
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="fibonacci_word_fractal.png")
    args = ap.parse_args()
    t0 = time.time()

    W = fib_words(26)
    F = [0, 1, 1]
    for i in range(3, 27):
        F.append(F[-1] + F[-2])
    lens_ok = all(len(W[n]) == F[n] for n in range(1, 27))
    prefix_ok = all(W[n + 1].startswith(W[n]) for n in range(2, 26))
    sub = "0"
    while len(sub) < len(W[24]):
        sub = "".join("01" if c == "0" else "0" for c in sub)
    sub_ok = sub[: len(W[24])] == W[24]
    dens = W[26].count("1") / len(W[26])
    check(1, "Fibonacci word", lens_ok and prefix_ok and sub_ok and abs(dens - 1 / PHI ** 2) < 1e-5,
          f"|S(n)| = F(n) for n <= 26 ({len(W[26])} digits), prefixes nest, 0->01 1->0 agrees, "
          f"density of 1s {dens:.6f} vs 1/phi^2 {1 / PHI ** 2:.6f}")

    pts = curve(W[23])  # 28657 steps
    key = pts[:, 0] * 10_000_000 + pts[:, 1]
    nverts = len(np.unique(key))
    e = np.sort(np.stack([key[:-1], key[1:]], 1), axis=1)
    nedges = len({(a, b) for a, b in e.tolist()})
    check(2, "self-avoiding", nverts == len(pts) and nedges == len(pts) - 1,
          f"{len(pts) - 1} steps: {nverts} distinct points of {len(pts)}, {nedges} distinct edges")

    ends = {n: curve(W[n])[-1].astype(float) for n in range(8, 26)}
    ratios = []
    for n in range(14, 23):
        ratios.append(np.linalg.norm(ends[n + 3]) / np.linalg.norm(ends[n]))
    r_last = ratios[-3:]
    check(3, "silver-ratio self-similarity", all(abs(r - SILVER) < 0.01 for r in r_last),
          f"|end(n+3)|/|end(n)| for n = 20..22: {', '.join(f'{r:.4f}' for r in r_last)} vs 1+sqrt2 = {SILVER:.4f}")

    big = curve(W[26]).astype(float)  # 121393 steps
    # box counting on the vertices (unit lattice), sizes well above 1
    span = big.max(0) - big.min(0)
    sizes = np.array([8, 16, 32, 64, 128])
    counts = []
    for s in sizes:
        b = np.floor((big - big.min(0)) / s).astype(np.int64)
        counts.append(len(np.unique(b[:, 0] * 1_000_000 + b[:, 1])))
    slope = -np.polyfit(np.log(sizes), np.log(counts), 1)[0]
    target = 3 * math.log(PHI) / math.log(SILVER)
    check(4, "box-counting dimension", abs(slope - target) < 0.08,
          f"boxes {counts} at sizes {sizes.tolist()}: slope {slope:.3f} vs 3 ln phi / ln(1+sqrt2) = {target:.4f} "
          f"(span {span[0]:.0f} x {span[1]:.0f})")

    fig, axs = plt.subplots(1, 3, figsize=(15, 5.4), facecolor="#101318")
    for ax, n, col in zip(axs, (17, 18, 22), ("#f2b134", "#5ec2b7", "#e86a5f")):
        p = curve(W[n])
        ax.plot(p[:, 0], p[:, 1], color=col, lw=0.6 if n > 20 else 1.1)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(f"n = {n} ({n % 3 == 0 and '3k' or n % 3 == 1 and '3k+1' or '3k+2'}), {F[n]} steps",
                     color="#dfe3ea", fontsize=11)
    fig.suptitle("Fibonacci word fractal, odd-even drawing rule", color="#dfe3ea", fontsize=14)
    fig.tight_layout()
    fig.savefig(args.out, dpi=110, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
