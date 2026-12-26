"""Costas arrays: dot patterns whose every shifted copy overlaps the original in at most one dot.

From the Wikipedia article: n dots on an n x n grid, one per row and column, with all n(n-1)/2 displacement
vectors distinct, which gives a 'thumbtack' ambiguity function for radar and sonar. Welch: powers of a primitive
root g mod p give an array of size p - 1 (3 mod 5 gives 3 4 2 1). Lempel-Golomb: for primitive elements a, b of
GF(q), a^i + b^j = 1 gives size q - 2; when a + b = 1, dropping the first row and column gives q - 3. Counts for
n = 1..10 are 1, 2, 4, 12, 40, 116, 200, 444, 760, 2160.

Our version (own code): Welch and Lempel-Golomb (with small finite-field tables), a backtracking counter that
prunes on repeated difference vectors, and the overlap ('ambiguity') map of a dot pattern against its shifts.

Run: python3 costas_array.py --out costas_array.png      (numpy + matplotlib, well under a minute)
"""
import argparse, itertools, sys, time
from math import gcd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="costas_array.png")
args = ap.parse_args()


def is_costas(perm):
    n = len(perm)
    if sorted(perm) != list(range(1, n + 1)):
        return False
    vecs = {(j - i, perm[j] - perm[i]) for i in range(n) for j in range(i + 1, n)}
    return len(vecs) == n * (n - 1) // 2

def count_costas(n):
    perm, used, seen = [], [False] * (n + 1), set()
    total = 0
    def go():
        nonlocal total
        k = len(perm)
        if k == n:
            total += 1; return
        for v in range(1, n + 1):
            if used[v]:
                continue
            new = [(k - i, v - perm[i]) for i in range(k)]
            if any(d in seen for d in new) or len(set(new)) < len(new):
                continue
            used[v] = True; perm.append(v); seen.update(new)
            go()
            used[v] = False; perm.pop(); seen.difference_update(new)
    go()
    return total

def primitive_roots(p):
    phi = p - 1
    fac = {q for q in range(2, phi + 1) if phi % q == 0 and all(q % r for r in range(2, int(q ** 0.5) + 1))}
    return [g for g in range(2, p) if all(pow(g, phi // q, p) != 1 for q in fac)]

def welch(p, g, shift=0):
    return [pow(g, i + shift, p) for i in range(1, p)]

def field(p, k, poly):
    q = p ** k
    vec = lambda x: [(x // p ** i) % p for i in range(k)]
    num = lambda v: sum(int(c) % p * p ** i for i, c in enumerate(v))
    add = [[num([a + b for a, b in zip(vec(x), vec(y))]) for y in range(q)] for x in range(q)]
    def mul1(x, y):
        a, b = vec(x), vec(y); prod = [0] * (2 * k - 1)
        for i, ai in enumerate(a):
            for j, bj in enumerate(b):
                prod[i + j] += ai * bj
        for d in range(2 * k - 2, k - 1, -1):
            c = prod[d]; prod[d] = 0
            for i, pc in enumerate(poly):
                prod[d - k + i] -= c * pc
        return num(prod[:k])
    mul = [[mul1(x, y) for y in range(q)] for x in range(q)]
    return add, mul

def primitive_elements(mul):
    q = len(mul); out = []
    for a in range(1, q):
        x, seen = 1, set()
        for _ in range(q - 1):
            x = mul[x][a]; seen.add(x)
        if len(seen) == q - 1:
            out.append(a)
    return out

def lempel_golomb(add, mul, a, b):
    q = len(mul)
    pa, pb = [1], [1]
    for _ in range(q - 2):
        pa.append(mul[pa[-1]][a]); pb.append(mul[pb[-1]][b])
    logb = {v: j for j, v in enumerate(pb)}
    perm = []
    for i in range(1, q - 1):
        target = [y for y in range(q) if add[pa[i]][y] == 1][0]     # b^j = 1 - a^i
        perm.append(logb[target])
    return perm

FIELDS = {5: field(5, 1, [0]), 7: field(7, 1, [0]), 8: field(2, 3, [1, 1, 0]), 9: field(3, 2, [1, 0]),
          11: field(11, 1, [0]), 13: field(13, 1, [0]), 16: field(2, 4, [1, 1, 0, 0])}

# [1] brute-force counts match the article's table
counts = [count_costas(n) for n in range(1, 11)]
check(1, "counts for n = 1..10 are 1, 2, 4, 12, 40, 116, 200, 444, 760, 2160", counts == [1, 2, 4, 12, 40, 116, 200, 444, 760, 2160],
      f"backtracking with repeated-vector pruning: {counts}")

# [2] the article's Welch example
check(2, "Welch with g = 3, p = 5 gives 3 4 2 1", welch(5, 3) == [3, 4, 2, 1] and is_costas(welch(5, 3)), f"{welch(5, 3)}")

# [3] Welch for every primitive root of primes up to 31, and all cyclic shifts
wel = {}
for p in (5, 7, 11, 13, 17, 19, 23, 29, 31):
    roots = primitive_roots(p)
    wel[p] = (len(roots), all(is_costas(welch(p, g, s)) for g in roots for s in range(p - 1)))
phi = lambda m: sum(gcd(m, k) == 1 for k in range(1, m + 1))
check(3, "every primitive root and every cyclic shift gives a Costas array", all(ok and nr == phi(p - 1) for p, (nr, ok) in wel.items()),
      f"primitive roots per prime (= phi(p-1)): {[(p, nr) for p, (nr, _) in wel.items()]}")

# [4] Lempel-Golomb for q = 5, 7, 8, 9, 11, 13, 16 with all pairs of primitive elements
lg = {}
for q, (add, mul) in FIELDS.items():
    pe = primitive_elements(mul)
    arrs = [lempel_golomb(add, mul, a, b) for a in pe for b in pe]
    lg[q] = (len(pe), all(sorted(x) == list(range(1, q - 1)) and is_costas(x) for x in arrs))
check(4, "Lempel-Golomb gives Costas arrays of size q - 2 for every pair of primitive elements", all(ok for _, ok in lg.values()),
      f"(q, primitive elements): {[(q, n) for q, (n, _) in lg.items()]}")

# [5] the a + b = 1 case drops a corner to size q - 3
gol = {}
for q, (add, mul) in FIELDS.items():
    pe = primitive_elements(mul)
    pairs = [(a, b) for a in pe for b in pe if add[a][b] == 1]
    ok = bool(pairs)
    for a, b in pairs:
        x = lempel_golomb(add, mul, a, b)
        ok &= x[0] == 1 and is_costas([v - 1 for v in x[1:]])
    gol[q] = (len(pairs), ok)
check(5, "when a + b = 1 the first dot sits in the corner and removing it leaves size q - 3", all(ok for _, ok in gol.values()),
      f"pairs with a + b = 1 per q: {[(q, n) for q, (n, _) in gol.items()]}")

# [6] the thumbtack: shifted copies overlap in at most one dot
def overlap_map(perm):
    n = len(perm); M = np.zeros((n, n), int); M[np.array(perm) - 1, np.arange(n)] = 1
    out = np.zeros((2 * n - 1, 2 * n - 1), int)
    for dy in range(-n + 1, n):
        for dx in range(-n + 1, n):
            a = M[max(dy, 0):n + min(dy, 0), max(dx, 0):n + min(dx, 0)]
            b = M[max(-dy, 0):n + min(-dy, 0), max(-dx, 0):n + min(-dx, 0)]
            out[dy + n - 1, dx + n - 1] = int((a * b).sum())
    return out
W = welch(31, 3)
amb = overlap_map(W)
rng = np.random.default_rng(4)
rnd = list(rng.permutation(30) + 1)
amb_r = overlap_map(rnd)
ident = list(range(1, 31))
side = lambda A: np.max(np.where(np.arange(A.size).reshape(A.shape) == A.size // 2, 0, A))
check(6, "a Costas array overlaps every shifted copy of itself in at most one dot", side(amb) == 1 and side(amb_r) > 1,
      f"30 x 30 Welch: largest off-centre overlap {side(amb)}; random permutation {side(amb_r)}; diagonal line {side(overlap_map(ident))}")

# [7] the 8 symmetries of the square keep Costas arrays Costas
def symmetries(perm):
    n = len(perm); M = np.zeros((n, n), int); M[np.array(perm) - 1, np.arange(n)] = 1
    out = []
    for k in range(4):
        for f in (False, True):
            R = np.rot90(np.fliplr(M) if f else M, k)
            out.append(list(np.argmax(R, axis=0) + 1))
    return out
syms = [s for p in (welch(13, 2), lempel_golomb(*FIELDS[16], *primitive_elements(FIELDS[16][1])[:2])) for s in symmetries(p)]
check(7, "rotations and reflections of a Costas array are Costas", all(is_costas(s) for s in syms), f"{len(syms)} images checked")

# [8] Welch arrays of size p - 1 have a dot at (p-1, 1)? : g^(p-1) = 1, so the last column always holds the bottom value 1
check(8, "every unshifted Welch array ends in the corner at value 1, and dropping it leaves a Costas array of size p - 2",
      all(welch(p, g)[-1] == 1 and is_costas([v - 1 for v in welch(p, g)[:-1]]) for p in wel for g in primitive_roots(p)),
      "g^(p-1) = 1 for every prime and root tested; the trimmed arrays pass the distinct-vector test")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#0e0f13")
def dots(ax, perm, title, col):
    n = len(perm)
    ax.set_facecolor("#0e0f13")
    for k in range(n + 1):
        ax.plot([k, k], [0, n], color="#2a2d36", lw=0.6); ax.plot([0, n], [k, k], color="#2a2d36", lw=0.6)
    ax.scatter(np.arange(n) + 0.5, np.array(perm) - 0.5, s=max(16, 1800 / n ** 1.2), color=col, zorder=3)
    ax.set_xlim(0, n); ax.set_ylim(0, n); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, color="#ddd", fontsize=10)
dots(fig.add_axes([0.02, 0.38, 0.3, 0.56]), W, "Welch, p = 31, g = 3 (30 x 30)", "#ffb347")
LG = lempel_golomb(*FIELDS[16], *primitive_elements(FIELDS[16][1])[:2])
dots(fig.add_axes([0.02, 0.03, 0.18, 0.3]), LG, "Lempel-Golomb, GF(16) (14 x 14)", "#7fd1ff")
for box, A, title in (([0.35, 0.38, 0.3, 0.56], amb, "Welch: overlap with every shift (thumbtack)"),
                      ([0.68, 0.38, 0.3, 0.56], amb_r, "random permutation: overlap with every shift")):
    a = fig.add_axes(box); a.imshow(A, cmap="magma", vmin=0, vmax=4); a.axis("off")
    a.set_title(title, color="#ddd", fontsize=10)
a = fig.add_axes([0.42, 0.07, 0.5, 0.22]); a.set_facecolor("#0e0f13")
a.bar(range(1, 11), counts, color="#9be37a"); a.set_yscale("log")
a.set_xticks(range(1, 11)); a.tick_params(colors="#bbb")
for s in a.spines.values():
    s.set_color("#555")
a.set_title("number of Costas arrays of order n (counted here)", color="#ddd", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
