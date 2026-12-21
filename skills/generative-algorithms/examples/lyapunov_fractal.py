"""Markus-Lyapunov fractals: the logistic map x -> r x (1 - x) driven by a periodic sequence of
two rates, r = a for 'A' and r = b for 'B' (e.g. "AB", "AABAB", "BBBBBBAAAAAA"). For every point
(a, b) of the plane, estimate the Lyapunov exponent

    lambda = 1/N sum_n ln | r_n (1 - 2 x_n) |

starting from x0 = 0.5 and skipping a transient. lambda < 0: the orbit settles on a stable cycle
(coloured, the "solid" shapes); lambda > 0: chaos (dark). lambda -> -infinity where the cycle
passes through x = 0.5 (superstable curves, drawn here as the dark ridges in the gold).

    python3 lyapunov_fractal.py --selftest
    python3 lyapunov_fractal.py --out lyapunov.png [--seq AABAB]
"""
import argparse, io, math, sys
import numpy as np
from PIL import Image, ImageDraw

FLOOR = -12.0  # clamp for ln(0) at superstable points


def lyapunov(a, b, seq, n=600, warm=200, x0=0.5):
    """a, b: arrays of the same shape. Returns the exponent per point."""
    rates = [a if ch == "A" else b for ch in seq]
    x = np.full(np.broadcast(a, b).shape, x0, float)
    acc = np.zeros_like(x)
    p = len(seq)
    for k in range(warm + n):
        r = rates[k % p]
        if k >= warm:
            d = np.abs(r * (1 - 2 * x))
            acc += np.log(np.maximum(d, math.exp(FLOOR)))
        x = r * x * (1 - x)
    return acc / n


def colour(lam):
    """Markus-style: stable (lambda < 0) in golds, deeper for more negative; chaos (lambda > 0) in
    blues fading to black. Returns uint8 RGB."""
    s = np.clip(-lam / 2.0, 0, 1) ** 0.6  # stability strength
    c = np.clip(lam / 0.8, 0, 1) ** 0.5   # chaos strength
    gold = np.stack([0.98 - 0.55 * s, 0.86 - 0.62 * s, 0.38 - 0.34 * s], -1)
    blue = np.stack([0.10 * (1 - c), 0.22 * (1 - c) + 0.05, 0.45 * (1 - c) + 0.10], -1)
    rgb = np.where((lam < 0)[..., None], gold, blue)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def grid(n, lo=2.0, hi=4.0):
    g = lo + (np.arange(n) + 0.5) / n * (hi - lo)
    A, B = np.meshgrid(g, g[::-1])  # a along x, b up
    return A, B


def selftest():
    ok = True

    def check(i, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), i, msg)
        ok &= bool(cond)

    # 1 on the diagonal a = b it is the plain logistic map: lambda(4) = ln 2. Starting at the
    #   critical point x0 = 0.5 fails exactly at r = 4: 0.5 -> 1 -> 0, the repelling fixed point.
    l4 = float(lyapunov(np.array([4.0]), np.array([4.0]), "AB", n=200000, warm=1000, x0=0.3)[0])
    l4c = float(lyapunov(np.array([4.0]), np.array([4.0]), "AB")[0])
    check(1, abs(l4 - math.log(2)) < 0.01 and abs(l4c - math.log(4)) < 1e-9,
          f"lambda at r = 4 from x0 = 0.3: {l4:.4f} vs ln 2 = {math.log(2):.4f}; from x0 = 0.5 the orbit lands on 0 "
          f"and gives ln 4 = {l4c:.4f}")

    # 2 stable fixed point: for 1 < r < 3, x* = 1 - 1/r and lambda = ln|2 - r| exactly
    r = np.linspace(1.2, 2.9, 18)
    r = r[np.abs(r - 2) > 0.05]
    lam = lyapunov(r, r, "A", n=4000, warm=4000)
    err = float(np.abs(lam - np.log(np.abs(2 - r))).max())
    check(2, err < 1e-6, f"fixed-point branch: lambda = ln|2 - r| within {err:.1e} on {len(r)} rates in (1.2, 2.9)")

    # 3 the classic one-parameter landmarks: 0 at the first period doubling, chaos past the
    #   accumulation point, the period-3 window stable
    pts = {2.95: "<0", 3.2: "<0", 3.5: "<0", 3.56: "<0", 3.58: ">0", 3.7: ">0", 3.83: "<0", 3.9: ">0"}
    vals = {k: float(lyapunov(np.array([k]), np.array([k]), "A", n=20000, warm=5000)[0]) for k in pts}
    good = all((v < 0) == (pts[k] == "<0") for k, v in vals.items())
    check(3, good, "logistic map signs: " + ", ".join(f"r {k}: {v:+.3f}" for k, v in vals.items())
          + " (chaos begins near 3.5699)")

    # 4 superstable: r = 2 puts x on 0.5 for ever, lambda hits the floor
    l2 = float(lyapunov(np.array([2.0]), np.array([2.0]), "A")[0])
    check(4, l2 <= FLOOR + 1e-9, f"r = 2 (superstable, x = 1/2 is fixed): lambda clamped at {l2:.1f}")

    # 5 swapping the letters mirrors the picture across the diagonal, exactly
    A, B = grid(96)
    la = lyapunov(A, B, "AABAB")
    lb = lyapunov(B, A, "BBABA")
    check(5, np.array_equal(la, lb), "lambda_AABAB(a, b) == lambda_BBABA(b, a) bit for bit")

    # 6 sequence "A" alone ignores b: every column is constant
    lA = lyapunov(A, B, "A")
    check(6, float(np.abs(lA - lA[:1]).max()) == 0.0, "sequence 'A': the picture does not depend on b")

    # 7 convergence with N
    A2, B2 = grid(64)
    l_ref = lyapunov(A2, B2, "AB", n=8000, warm=500)
    ch = l_ref > 0.05  # chaotic pixels converge slowly (stable ones settle almost at once)
    d = [float(np.mean(np.abs(lyapunov(A2, B2, "AB", n=nn, warm=500) - l_ref)[ch])) for nn in (100, 400, 1600)]
    check(7, d[0] > d[1] > d[2], f"chaotic pixels ({ch.mean()*100:.0f}%): mean |lambda_N - lambda_8000| for N = 100, 400, 1600: "
          + ", ".join(f"{x:.4f}" for x in d))

    # 8 rotating the sequence (same letters, other start) changes the sign only in a thin set:
    #   multistable or slow points
    lr = lyapunov(A, B, "ABAAB")
    flip = float(((la < 0) != (lr < 0)).mean())
    check(8, flip < 0.05, f"'AABAB' vs its rotation 'ABAAB': {flip*100:.2f}% of pixels change sign")

    # 9 the AB picture has both stable and chaotic regions
    lab = lyapunov(*grid(128), "AB")
    chaos = float((lab > 0).mean())
    check(9, 0.1 < chaos < 0.9, f"'AB' on [2, 4]^2: {chaos*100:.1f}% chaotic, {100-chaos*100:.1f}% stable")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default="lyapunov_fractal.png")
    ap.add_argument("--seq", default="BBBBBBAAAAAA")
    a = ap.parse_args()
    ok = selftest()
    if a.selftest:
        sys.exit(0 if ok else 1)
    n = 360
    tiles = []
    for seq, lo, hi in (("AB", 2.0, 4.0), ("AABAB", 2.0, 4.0), (a.seq, 3.4, 4.0)):
        A, B = grid(n, lo, hi)
        tiles.append((seq, lo, hi, colour(lyapunov(A, B, seq, n=500, warm=150))))
    tiles2 = [colour(lyapunov(*grid(n, lo, hi), seq, n=500, warm=150)) for seq, lo, hi, _ in tiles[:1]]
    same = np.array_equal(tiles2[0], tiles[0][3])
    print(("PASS" if same else "FAIL"), 10, "same sequence and grid give the same image")
    ok &= same
    pic = Image.new("RGB", (3 * n + 40, n + 40), (16, 18, 24))
    d = ImageDraw.Draw(pic)
    for k, (seq, lo, hi, img) in enumerate(tiles):
        pic.paste(Image.fromarray(img), (10 + k * (n + 10), 30))
        d.text((12 + k * (n + 10), 10), f"{seq}   a, b in [{lo:g}, {hi:g}]", fill=(220, 220, 225))
    pic.save(a.out)
    print(f"lyapunov_fractal: 3 panels {n}x{n} -> {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
