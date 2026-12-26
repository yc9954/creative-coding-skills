"""Hadamard matrices as black-and-white pixel art: Sylvester (Walsh), Paley I and II, and the order rule.

From the Wikipedia article: a Hadamard matrix has entries +1 and -1 with mutually orthogonal rows, so any two rows
agree in exactly half their columns; its order must be 1, 2 or a multiple of 4; Kronecker products (Sylvester,
also called Walsh matrices) give every power of 2, and a product of orders n and m gives order nm; Paley's
constructions give order q + 1 for a prime power q = 3 mod 4 and 2(q + 1) for q = 1 mod 4; Hadamard matrices
reach the largest determinant among matrices with entries of size at most 1; 92 is the smallest order neither
construction gives.

Our version (own code): Paley I and II from the quadratic character of GF(q), including GF(27) from an irreducible
cubic; row-by-row backtracking to show small orders that cannot exist; an exhaustive 4 x 4 determinant search;
Walsh (sequency) ordering by counting sign changes.

Run: python3 hadamard_matrix.py --out hadamard_matrix.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="hadamard_matrix.png")
args = ap.parse_args()


def is_hadamard(H):
    n = len(H)
    return set(np.unique(H)) <= {-1, 1} and np.array_equal(H @ H.T, n * np.eye(n, dtype=int))

def sylvester(k):
    H = np.array([[1]])
    for _ in range(k):
        H = np.block([[H, H], [H, -H]])
    return H

def gf(p, k, poly):
    """Elements 0..p^k-1 as base-p digit vectors; poly = low coefficients of the monic irreducible of degree k."""
    q = p ** k
    vec = lambda x: [(x // p ** i) % p for i in range(k)]
    num = lambda v: sum(int(c) % p * p ** i for i, c in enumerate(v))
    sub = np.array([[num([a - b for a, b in zip(vec(x), vec(y))]) for y in range(q)] for x in range(q)])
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
    squares = {mul1(x, x) for x in range(1, q)}
    chi = np.array([0] + [1 if x in squares else -1 for x in range(1, q)])
    return sub, chi

def jacobsthal(sub, chi):
    return chi[sub.T]                                       # Q[i, j] = chi(j - i)

def paley1(sub, chi):
    q = len(chi); Q = jacobsthal(sub, chi)
    S = np.zeros((q + 1, q + 1), int)
    S[0, 1:] = 1; S[1:, 0] = -1; S[1:, 1:] = Q
    return S + np.eye(q + 1, dtype=int)

def paley2(sub, chi):
    q = len(chi); Q = jacobsthal(sub, chi)
    C = np.zeros((q + 1, q + 1), int)
    C[0, 1:] = 1; C[1:, 0] = 1; C[1:, 1:] = Q
    A, B = np.array([[1, 1], [1, -1]]), np.array([[1, -1], [-1, -1]])
    return np.kron(C, A) + np.kron(np.eye(q + 1, dtype=int), B)

prime = lambda p: gf(p, 1, [0])

# [1] Sylvester orders 1..256
syl = {2 ** k: is_hadamard(sylvester(k)) for k in range(9)}
check(1, "Sylvester products are Hadamard for orders 1 to 256", all(syl.values()), f"orders {list(syl)}")

# [2] Paley I for q = 3 mod 4, including GF(27)
P1 = {q: paley1(*prime(q)) for q in (3, 7, 11, 19, 23, 31, 43)}
P1[27] = paley1(*gf(3, 3, [1, 2, 0]))                       # x^3 + 2x + 1 over GF(3)
check(2, "Paley I gives order q + 1 for q = 3, 7, 11, 19, 23, 27, 31, 43", all(is_hadamard(H) and len(H) == q + 1 for q, H in P1.items()),
      f"orders {sorted(len(H) for H in P1.values())}")

# [3] Paley II for q = 1 mod 4
P2 = {q: paley2(*gf(*spec)) for q, spec in ((5, (5, 1, [0])), (9, (3, 2, [1, 0])), (13, (13, 1, [0])), (17, (17, 1, [0])), (25, (5, 2, [2, 0])))}
check(3, "Paley II gives order 2(q + 1) for q = 5, 9, 13, 17, 25", all(is_hadamard(H) and len(H) == 2 * (q + 1) for q, H in P2.items()),
      f"orders {[len(H) for H in P2.values()]}")

# [4] rows agree in exactly half their columns
H28 = P1[27]
agree = [(H28[i] == H28[j]).sum() for i, j in itertools.combinations(range(28), 2)]
check(4, "any two rows agree in exactly half the columns", set(agree) == {14}, f"order 28 from GF(27): all {len(agree)} row pairs agree in {sorted(int(v) for v in set(agree))} columns")

# [5] no Hadamard matrix of order 3, 5, 6 or 7 (normalised rows, backtracking)
def exists(n):
    if n == 1:
        return True
    rows = [np.array(r) for r in itertools.product((1, -1), repeat=n) if r[0] == 1]
    first = np.ones(n, int)
    def go(acc):
        if len(acc) == n:
            return True
        for r in rows:
            if all(int(r @ a) == 0 for a in acc):
                if go(acc + [r]):
                    return True
        return False
    return go([first])
ex = {n: exists(n) for n in range(1, 9)}
check(5, "orders 1, 2, 4, 8 exist and 3, 5, 6, 7 do not", ex == {1: True, 2: True, 3: False, 4: True, 5: False, 6: False, 7: False, 8: True},
      f"exhaustive search with the first row all +1: {ex}")

# [6] the determinant bound: n^(n/2), reached only by Hadamard matrices (4 x 4 exhaustive)
dets = []
best, all_had = 0, True
for bits in range(1 << 16):
    M = np.array([1 if bits >> i & 1 else -1 for i in range(16)]).reshape(4, 4)
    d = abs(round(np.linalg.det(M)))
    if d > best:
        best = d
    if d == 16:
        all_had &= is_hadamard(M)
    dets.append(d)
dets = np.array(dets)
n_max = int((dets == 16).sum())
check(6, "the largest 4 x 4 determinant is 16 = 4^2, and only Hadamard matrices reach it", best == 16 and all_had and n_max > 0,
      f"all 65536 sign matrices: max |det| {best}, reached by {n_max} matrices, every one of them Hadamard")
rng = np.random.default_rng(3)
rand = [abs(np.linalg.det(rng.choice([-1, 1], (12, 12)))) for _ in range(2000)]
print(f"     12 x 12: Paley |det| = {abs(np.linalg.det(P1[11])):.0f} = 12^6 = {12 ** 6}; best of 2000 random sign matrices {max(rand):.0f}")

# [7] Kronecker product of orders 12 and 2, and 12 and 12
check(7, "Kronecker products of Hadamard matrices are Hadamard (12 x 2 = 24, 12 x 12 = 144)",
      is_hadamard(np.kron(P1[11], sylvester(1))) and is_hadamard(np.kron(P1[11], P1[11])), "orders 24 and 144")

# [8] Walsh (sequency) order: rows of Sylvester 64 have 0..63 sign changes, each once
W = sylvester(6)
changes = (np.diff(W, axis=1) != 0).sum(1)
check(8, "the 64 rows of Sylvester 64 have 0 to 63 sign changes, each once", sorted(changes) == list(range(64)),
      "sorting by sign changes gives the Walsh functions in sequency order")
W_seq = W[np.argsort(changes)]

# render
fig = plt.figure(figsize=(16, 9), facecolor="#efece4")
panels = [(W_seq, "Sylvester 64 in Walsh (sequency) order"), (P1[31], "Paley I, q = 31 (order 32)"),
          (P1[27], "Paley I over GF(27) (order 28)"), (P2[17], "Paley II, q = 17 (order 36)")]
for i, (H, t) in enumerate(panels):
    a = fig.add_axes([0.02 + i * 0.245, 0.38, 0.22, 0.56])
    a.imshow(H, cmap="gray", interpolation="nearest"); a.axis("off"); a.set_title(t, fontsize=10)
a = fig.add_axes([0.06, 0.07, 0.4, 0.24])
a.hist(np.log10(np.array(rand) + 1), bins=40, color="#7a8fa6")
a.axvline(np.log10(12 ** 6), color="#c0392b", lw=2)
a.set_xlabel("log10 |det| of 12 x 12 sign matrices"); a.set_title("2000 random matrices vs the Paley matrix (red)", fontsize=10)
a = fig.add_axes([0.55, 0.05, 0.4, 0.28])
x = np.arange(64)
for r in range(6):
    a.step(x, W_seq[r * 6 + 1] * 0.4 + r, where="post", color=plt.cm.viridis(r / 6))
a.axis("off"); a.set_title("Walsh functions with 1, 7, 13, 19, 25, 31 sign changes", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
