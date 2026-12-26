"""Graeco-Latin squares (orthogonal Latin squares) as colour tilings, with finite-field constructions.

From the Wikipedia article on mutually orthogonal Latin squares: two Latin squares are orthogonal when every
ordered pair of symbols appears once; Euler's 36 officers problem asks for such a pair of order 6, which Tarry
showed impossible; pairs exist for every order except 2 and 6; at most n - 1 squares can be mutually
orthogonal, and complete sets exist for prime powers via GF(q); for a prime p, L_r(i, j) = i + r j mod p.
Known maxima for n = 2..9 are 1, 2, 3, 4, 1, 6, 7, 8.

Our version (own code): small finite fields GF(4), GF(8), GF(9) from irreducible polynomials, complete MOLS sets,
brute-force Latin square counts, and transversal search on cyclic squares (a square has an orthogonal mate only
if it splits into n disjoint transversals).

Run: python3 graeco_latin.py --out graeco_latin.png      (numpy + matplotlib, a few seconds)
"""
import argparse, itertools, sys, time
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
ap.add_argument("--out", default="graeco_latin.png")
args = ap.parse_args()


def is_latin(L):
    n = len(L)
    return all(sorted(r) == list(range(n)) for r in L) and all(sorted(c) == list(range(n)) for c in L.T)

def orthogonal(A, B):
    n = len(A)
    return len(set(zip(A.ravel(), B.ravel()))) == n * n

def all_mols(sqs):
    return all(orthogonal(a, b) for a, b in itertools.combinations(sqs, 2))

def field(p, k, poly):
    """GF(p^k): elements are base-p digit vectors; poly gives the low coefficients of the monic irreducible."""
    q = p ** k
    vec = lambda x: [(x // p ** i) % p for i in range(k)]
    num = lambda v: sum(int(c) % p * p ** i for i, c in enumerate(v))
    add = np.array([[num([a + b for a, b in zip(vec(x), vec(y))]) for y in range(q)] for x in range(q)])
    def mul1(x, y):
        a, b = vec(x), vec(y)
        prod = [0] * (2 * k - 1)
        for i, ai in enumerate(a):
            for j, bj in enumerate(b):
                prod[i + j] += ai * bj
        for d in range(2 * k - 2, k - 1, -1):          # reduce by x^k = -poly
            c = prod[d]; prod[d] = 0
            for i, pc in enumerate(poly):
                prod[d - k + i] -= c * pc
        return num(prod[:k])
    mul = np.array([[mul1(x, y) for y in range(q)] for x in range(q)])
    return add, mul

def complete_set(add, mul):
    q = len(add); i, j = np.indices((q, q))
    return [add[i, mul[r, j]] for r in range(1, q)]

# [1] prime orders: L_r(i, j) = i + r j mod p gives p - 1 mutually orthogonal squares
prime_ok = {}
for p in (3, 5, 7, 11):
    i, j = np.indices((p, p))
    sq = [(i + r * j) % p for r in range(1, p)]
    prime_ok[p] = all(is_latin(s) for s in sq) and all_mols(sq)
check(1, "for primes 3, 5, 7, 11 the p - 1 squares i + r j are mutually orthogonal", all(prime_ok.values()),
      f"complete sets of sizes {[p - 1 for p in prime_ok]}: {prime_ok}")

# [2] prime powers through finite fields
fields = {4: field(2, 2, [1, 1]), 8: field(2, 3, [1, 1, 0]), 9: field(3, 2, [1, 0])}   # x^2+x+1, x^3+x+1, x^2+1
pp = {}
for q, (add, mul) in fields.items():
    is_field = all(sorted(row) == list(range(1, q)) for row in mul[1:, 1:])           # every non-zero element invertible
    sq = complete_set(add, mul)
    pp[q] = is_field and all(is_latin(s) for s in sq) and all_mols(sq)
check(2, "GF(4), GF(8), GF(9) give complete sets of 3, 7 and 8 squares", all(pp.values()),
      f"field tables valid and squares mutually orthogonal: {pp}")

# [3, 4] brute-force Latin squares of order 3 and 4, and the n - 1 bound for order 4
def latin_squares(n):
    rows = list(itertools.permutations(range(n)))
    out = []
    def go(acc):
        if len(acc) == n:
            out.append(np.array(acc)); return
        for r in rows:
            if all(r[c] != a[c] for a in acc for c in range(n)):
                go(acc + [r])
    go([])
    return out
L3, L4 = latin_squares(3), latin_squares(4)
reduced4 = [L for L in L4 if list(L[0]) == list(range(4)) and list(L[:, 0]) == list(range(4))]
check(3, "order 3 has 12 Latin squares, order 4 has 576 (4 reduced)", len(L3) == 12 and len(L4) == 576 and len(reduced4) == 4,
      f"counted {len(L3)}, {len(L4)} and {len(reduced4)} by backtracking (our count; the article gives none)")
three = complete_set(*fields[4])
fourth = [L for L in L4 if all(orthogonal(L, s) for s in three)]
check(4, "no fourth square is orthogonal to a complete set of order 4", len(fourth) == 0,
      f"tested all 576 order-4 squares against the 3 from GF(4): {len(fourth)} fit, so this complete set cannot be extended")

# [5] order 2 has no orthogonal pair
L2 = latin_squares(2)
check(5, "order 2: no orthogonal pair", not any(orthogonal(a, b) for a in L2 for b in L2),
      f"both order-2 squares checked against each other and themselves")

# [6] transversals of cyclic squares: none for even n, so cyclic squares of even order have no mate
def transversals(L):
    n = len(L); count = 0
    def go(r, cols, syms):
        nonlocal count
        if r == n:
            count += 1; return
        for c in range(n):
            if not cols >> c & 1 and not syms >> L[r, c] & 1:
                go(r + 1, cols | 1 << c, syms | 1 << L[r, c])
    go(0, 0, 0)
    return count
tc = {n: transversals(np.add.outer(np.arange(n), np.arange(n)) % n) for n in range(2, 10)}
check(6, "cyclic squares have transversals for odd n and none for even n", all((tc[n] > 0) == (n % 2 == 1) for n in tc),
      f"transversal counts n = 2..9: {tc}")

# [7] the order-6 square that the order-4/5 product would need: a direct product 2 x 3 fails, as Euler's case predicts
two = np.array([[0, 1], [1, 0]]); three3 = np.add.outer(np.arange(3), np.arange(3)) % 3
prod = (two[:, None, :, None] * 3 + three3[None, :, None, :]).reshape(6, 6)
check(7, "the direct product of orders 2 and 3 is Latin but has no transversal", is_latin(prod) and transversals(prod) == 0,
      "it is the cyclic group of order 6 in disguise, so it has no mate; Tarry's full proof for order 6 is not re-run here")

# [8] the direct product of two order-3 pairs gives an order-9 pair (the product construction works when both factors have pairs)
a3, b3 = [(np.add.outer(np.arange(3), r * np.arange(3))) % 3 for r in (1, 2)]
A9 = (a3[:, None, :, None] * 3 + a3[None, :, None, :]).reshape(9, 9)
B9 = (b3[:, None, :, None] * 3 + b3[None, :, None, :]).reshape(9, 9)
check(8, "product of two order-3 pairs is an order-9 pair", is_latin(A9) and is_latin(B9) and orthogonal(A9, B9),
      "81 distinct ordered pairs")

# render: background colour from one square, inner disc from its mate
fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")
def tile(ax, A, B, title, cm1="tab10", cm2="Set3"):
    n = len(A)
    c1, c2 = plt.get_cmap(cm1), plt.get_cmap(cm2)
    for (r, c), v in np.ndenumerate(A):
        ax.add_patch(plt.Rectangle((c, n - 1 - r), 1, 1, color=c1(v % 10)))
        ax.add_patch(plt.Circle((c + 0.5, n - 0.5 - r), 0.3, color=c2(B[r, c] % 12), ec="#222", lw=0.6))
    ax.set_xlim(0, n); ax.set_ylim(0, n); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=11)
s5 = [np.add.outer(np.arange(5), r * np.arange(5)) % 5 for r in (1, 2)]
tile(fig.add_axes([0.02, 0.1, 0.3, 0.8]), s5[0], s5[1], "order 5: i + j and i + 2j (mod 5)")
s8 = complete_set(*fields[8])
tile(fig.add_axes([0.35, 0.1, 0.3, 0.8]), s8[0], s8[3], "order 8 from GF(8): 64 distinct colour pairs")
tile(fig.add_axes([0.68, 0.1, 0.3, 0.8]), A9, B9, "order 9: product of two order-3 pairs")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
