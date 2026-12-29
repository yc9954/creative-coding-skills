"""Calkin-Wilf tree and Stern's diatomic sequence: a binary tree holding every
positive rational exactly once, drawn and checked.

Root 1/1; the children of a/b are a/(a+b) (left) and (a+b)/b (right).
Breadth-first order gives 1/1, 1/2, 2/1, 1/3, 3/2, 2/3, 3/1, ... and the n-th
term (from 0) is fusc(n)/fusc(n+1), Stern's diatomic sequence.

Checks:
 1. the first 20 levels hold 1,048,575 distinct reduced fractions, and every
    reduced p/q with p+q <= 21 is among them
 2. breadth-first order equals fusc(n)/fusc(n+1) and Newman's step
    x -> 1/(2 floor(x) - x + 1), and each denominator is the next numerator
 3. each level is the Stern-Brocot level with positions bit-reversed
 4. fusc(n+1) counts hyperbinary representations of n (powers of 2, each at
    most twice), and the run lengths of the index in binary give the continued
    fraction (index 1081 -> 53/37, 3/4 -> index 14)
 5. render is not blank and runs in reasonable time
"""
import argparse, sys, time
from fractions import Fraction
from math import gcd, floor
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def cw_levels(depth):
    """List of (num, den) int64 arrays, level 0 .. depth-1, left to right."""
    a = np.array([1], dtype=np.int64)
    b = np.array([1], dtype=np.int64)
    out = [(a, b)]
    for _ in range(depth - 1):
        na = np.empty(2 * len(a), dtype=np.int64)
        nb = np.empty_like(na)
        na[0::2], nb[0::2] = a, a + b          # left child a/(a+b)
        na[1::2], nb[1::2] = a + b, b          # right child (a+b)/b
        a, b = na, nb
        out.append((a, b))
    return out


def sb_levels(depth):
    """Stern-Brocot levels by mediants of the bounding fractions."""
    out = []
    # each node carries (left bound, right bound); value is their mediant
    L = [((0, 1), (1, 0))]
    for _ in range(depth):
        vals = [(l[0] + r[0], l[1] + r[1]) for l, r in L]
        out.append(vals)
        nxt = []
        for (l, r), m in zip(L, vals):
            nxt.append((l, m))
            nxt.append((m, r))
        L = nxt
    return out


def fusc_table(n):
    f = np.zeros(n + 1, dtype=np.int64)
    f[1] = 1
    for i in range(2, n + 1):
        f[i] = f[i // 2] if i % 2 == 0 else f[i // 2] + f[i // 2 + 1]
    return f


def hyperbinary(n):
    """Count ways to write n as a sum of powers of 2, each used 0, 1 or 2 times."""
    pows = []
    p = 1
    while p <= n:
        pows.append(p)
        p *= 2
    memo = {}

    def go(i, rem):
        if rem == 0:
            return 1
        if i < 0:
            return 0
        key = (i, rem)
        if key not in memo:
            memo[key] = sum(go(i - 1, rem - c * pows[i]) for c in range(3) if c * pows[i] <= rem)
        return memo[key]
    return go(len(pows) - 1, n)


def cf_from_index(i):
    """Continued fraction from run lengths of binary i, read from the low end."""
    bits = bin(i)[2:]
    runs = []
    cur, cnt = bits[-1], 0
    for c in reversed(bits):
        if c == cur:
            cnt += 1
        else:
            runs.append(cnt)
            cur, cnt = c, 1
    runs.append(cnt)
    if bits[-1] == "0":  # value < 1: integer part 0
        runs = [0] + runs
    return runs


def cf_value(cf):
    x = Fraction(cf[-1])
    for t in reversed(cf[:-1]):
        x = t + 1 / x
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="calkin_wilf_tree.png")
    args = ap.parse_args()
    t0 = time.time()

    D = 20
    lv = cw_levels(D)
    A = np.concatenate([a for a, _ in lv])
    B = np.concatenate([b for _, b in lv])
    keys = A * 10_000_000 + B
    distinct = len(np.unique(keys))
    reduced = bool(np.all(np.gcd(A, B) == 1))
    have = set(keys.tolist())
    want = [(p, s - p) for s in range(2, 22) for p in range(1, s) if gcd(p, s - p) == 1]
    missing = sum(1 for p, q in want if p * 10_000_000 + q not in have)
    check(1, "every rational once", distinct == len(A) == 2 ** D - 1 and reduced and missing == 0,
          f"{len(A)} nodes in {D} levels, {distinct} distinct, all reduced: {reduced}; "
          f"{len(want)} reduced p/q with p+q <= 21, {missing} missing")

    N = 100_000
    f = fusc_table(N + 2)
    bfs_a, bfs_b = A[:N], B[:N]
    fusc_ok = bool(np.all(bfs_a == f[1:N + 1]) and np.all(bfs_b == f[2:N + 2]))
    chain_ok = bool(np.all(bfs_b[:-1] == bfs_a[1:]))
    x = Fraction(1)
    newman_bad = 0
    for n in range(1, 20000):
        x = 1 / (2 * floor(x) - x + 1)
        if x != Fraction(int(bfs_a[n]), int(bfs_b[n])):
            newman_bad += 1
    check(2, "Stern diatomic and Newman", fusc_ok and chain_ok and newman_bad == 0,
          f"first {N} terms equal fusc(n)/fusc(n+1): {fusc_ok}; denominator = next numerator: {chain_ok}; "
          f"Newman's step over 20000 terms, {newman_bad} mismatches")

    S = 16
    sb = sb_levels(S)
    rev_bad = 0
    for k in range(S):
        a, b = lv[k]
        for j in range(2 ** k):
            r = int(bin(j)[2:].zfill(k)[::-1], 2) if k else 0
            if (int(a[r]), int(b[r])) != sb[k][j]:
                rev_bad += 1
    check(3, "bit reversal of Stern-Brocot", rev_bad == 0,
          f"{2 ** S - 1} nodes in levels 0..{S - 1}, {rev_bad} mismatches")

    hb_bad = sum(1 for n in range(0, 601) if hyperbinary(n) != f[n + 1])
    q1081 = cf_value(cf_from_index(1081))
    cf_bad = 0
    for i in range(1, 5000):
        if cf_value(cf_from_index(i)) != Fraction(int(A[i - 1]), int(B[i - 1])):
            cf_bad += 1
    idx34 = 1 + next(i for i in range(len(A)) if A[i] == 3 and B[i] == 4)
    check(4, "hyperbinary and run lengths",
          hb_bad == 0 and hyperbinary(6) == 3 and q1081 == Fraction(53, 37) and idx34 == 14 and cf_bad == 0,
          f"hyperbinary(n) = fusc(n+1) for n <= 600 ({hb_bad} bad, n = 6 gives {hyperbinary(6)}); "
          f"index 1081 -> {cf_from_index(1081)} = {q1081}; 3/4 at index {idx34}; "
          f"run lengths match the tree for indices 1..4999 ({cf_bad} bad)")

    fig = plt.figure(figsize=(15, 9), facecolor="#101318")
    ax = fig.add_axes([0.02, 0.42, 0.96, 0.52])
    show = 5
    for k in range(show):
        a, b = lv[k]
        n = 2 ** k
        xs = (np.arange(n) + 0.5) / n
        for j in range(n):
            if k + 1 < show:
                for c in (2 * j, 2 * j + 1):
                    ax.plot([xs[j], (c + 0.5) / (2 * n)], [-k, -k - 1], color="#4a5260", lw=0.8, zorder=1)
            ax.text(xs[j], -k, f"{a[j]}/{b[j]}", ha="center", va="center", fontsize=11 if k < 4 else 8.5,
                    color="#f2f4f8", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.25", fc="#2b5f8a" if a[j] < b[j] else ("#5a5f6a" if a[j] == b[j] else "#8a4b2b"), ec="none"))
    ax.set_xlim(0, 1)
    ax.set_ylim(-show + 0.5, 0.5)
    ax.axis("off")
    ax.set_title("Calkin-Wilf tree: children of a/b are a/(a+b) and (a+b)/b (blue < 1, orange > 1)",
                 color="#dfe3ea", fontsize=13)
    ax2 = fig.add_axes([0.06, 0.07, 0.9, 0.3], facecolor="#101318")
    m = 1024
    ax2.plot(np.arange(m), f[:m], color="#f2b134", lw=0.8)
    ax2.set_title("Stern's diatomic sequence fusc(n), n < 1024", color="#dfe3ea", fontsize=11)
    ax2.tick_params(colors="#9aa3b2")
    for s in ax2.spines.values():
        s.set_color("#4a5260")
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
