"""Magic squares of any order, and the 'magic line' pictures you get by joining 1, 2, 3, ... in order.

From the Wikipedia article: a normal magic square of order n holds 1..n^2 with every row, column and both
diagonals summing to the magic constant (15, 34, 65, 111, 175, 260 for n = 3..8); de la Loubere's method
builds odd orders; doubly even orders (n = 4k) are easy to generate; Conway's LUX method (and Strachey's)
handles singly even orders (n = 4k + 2); there is essentially one square of order 3, the Lo Shu, and 880 of
order 4 (Frenicle).

Our version (own code): de la Loubere (start top middle, step up-right with wrap, drop down when blocked);
doubly even by keeping the cells on the diagonals of each 4x4 tile and complementing the rest; LUX by blowing
up an odd square of order 2m+1 into 2x2 blocks filled in L, U or X order. Order 3 is checked by brute force.

Run: python3 magic_square.py --out magic_square.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="magic_square.png")
args = ap.parse_args()


def odd(n):
    sq = np.zeros((n, n), int)
    i, j = 0, n // 2
    for v in range(1, n * n + 1):
        sq[i, j] = v
        ni, nj = (i - 1) % n, (j + 1) % n
        if sq[ni, nj]:
            ni, nj = (i + 1) % n, j
        i, j = ni, nj
    return sq


def doubly_even(n):
    a = np.arange(1, n * n + 1).reshape(n, n)
    i, j = np.indices((n, n))
    keep = ((i % 4) == (j % 4)) | (((i % 4) + (j % 4)) == 3)      # diagonals of each 4x4 tile
    return np.where(keep, n * n + 1 - a, a)


def lux(n):
    m = (n - 2) // 4
    base = odd(2 * m + 1)
    pat = np.full((2 * m + 1, 2 * m + 1), "X", dtype="<U1")
    pat[:m + 1] = "L"
    pat[m + 1] = "U"
    pat[m, m], pat[m + 1, m] = "U", "L"                            # swap the middle U with the L above it
    blocks = {"L": [[4, 1], [2, 3]], "U": [[1, 4], [2, 3]], "X": [[1, 4], [3, 2]]}
    sq = np.zeros((n, n), int)
    for r in range(2 * m + 1):
        for c in range(2 * m + 1):
            sq[2 * r:2 * r + 2, 2 * c:2 * c + 2] = 4 * (base[r, c] - 1) + np.array(blocks[pat[r, c]])
    return sq


def magic(n):
    return odd(n) if n % 2 else doubly_even(n) if n % 4 == 0 else lux(n)


def is_magic(sq):
    n = len(sq); M = n * (n * n + 1) // 2
    sums = list(sq.sum(0)) + list(sq.sum(1)) + [np.trace(sq), np.trace(np.fliplr(sq))]
    return all(s == M for s in sums) and sorted(sq.ravel()) == list(range(1, n * n + 1))

# [1, 2] every order 3..16 works, and the constants match the article
orders = range(3, 17)
ok_all = {n: is_magic(magic(n)) for n in orders}
consts = [n * (n * n + 1) // 2 for n in range(3, 9)]
check(1, "orders 3 to 16 all come out magic", all(ok_all.values()),
      f"magic for n = {[n for n, v in ok_all.items() if v]}")
check(2, "the magic constants are 15, 34, 65, 111, 175, 260", consts == [15, 34, 65, 111, 175, 260],
      f"n(n^2+1)/2 for n = 3..8: {consts}")

# [3] order 3 by brute force: 8 squares, one up to rotation and reflection
sols = []
for perm in itertools.permutations(range(1, 10)):
    if perm[0] + perm[1] + perm[2] != 15 or perm[3] + perm[4] + perm[5] != 15:
        continue
    s = np.array(perm).reshape(3, 3)
    if is_magic(s):
        sols.append(s)
def canon(s):
    vs = [s, np.rot90(s), np.rot90(s, 2), np.rot90(s, 3)]
    vs += [np.fliplr(v) for v in vs]
    return min(tuple(v.ravel()) for v in vs)
lo_shu = [s for s in sols if s[2, 1] == 1 and s[0, 2] == 2]
check(3, "order 3: 8 squares, all one square turned or flipped (the Lo Shu)", len(sols) == 8 and len({canon(s) for s in sols}) == 1 and len(lo_shu) == 1,
      f"{len(sols)} squares found among 9! arrangements, {len({canon(s) for s in sols})} up to symmetry; "
      f"Lo Shu (1 bottom middle, 2 top right): {lo_shu[0].tolist()}")

# [4] symmetries and the complement keep a square magic
s5 = magic(5)
variants = [np.rot90(s5, k) for k in range(4)] + [np.fliplr(np.rot90(s5, k)) for k in range(4)] + [26 - s5]
check(4, "turning, flipping and complementing keep it magic", all(is_magic(v) for v in variants),
      "all 8 rotations and reflections of the order-5 square, and 26 - square, are magic")

# [5] associative squares: opposite cells sum to n^2 + 1
def associative(sq):
    n = len(sq)
    return np.all(sq + np.rot90(sq, 2) == n * n + 1)
assoc = {n: associative(magic(n)) for n in orders}
check(5, "the odd and doubly even constructions are associative, LUX is not", all(assoc[n] for n in orders if n % 2 or n % 4 == 0)
      and not any(assoc[n] for n in orders if n % 4 == 2),
      f"associative for n = {[n for n in orders if assoc[n]]}; not for {[n for n in orders if not assoc[n]]}")

# [6] magic lines: joining 1..n^2 in order; associative squares give a centrally symmetric line
def line(sq):
    n = len(sq)
    pos = np.zeros((n * n, 2))
    for (i, j), v in np.ndenumerate(sq):
        pos[v - 1] = (j, n - 1 - i)
    return pos
L8 = line(magic(8))
c = (len(magic(8)) - 1) / 2
sym = np.allclose(2 * c - L8, L8[::-1])
L6 = line(magic(6))
sym6 = np.allclose(5 - L6, L6[::-1])
check(6, "the magic line of an associative square is point-symmetric", sym and not sym6,
      f"order 8: turning the path 180 degrees gives it back reversed ({sym}); order 6 (LUX): {sym6}")

# [7] de la Loubere's steps: up-right except right after each multiple of n
s7 = odd(7); pos7 = line(s7)
steps = np.diff(pos7, axis=0)
steps = (steps + 3.5) % 7 - 3.5                      # undo the wrap-around
downs = [k for k, d in enumerate(steps, start=1) if np.allclose(d, (0, -1))]
check(7, "de la Loubere: every step goes up-right except the one after each multiple of n", downs == list(range(7, 49, 7))
      and sum(np.allclose(d, (1, 1)) for d in steps) == 48 - len(downs),
      f"drops after {downs}; the other {48 - len(downs)} steps are up-right")

# [8] LUX blocks: each 2x2 block holds four consecutive values
s10 = lux(10)
blk = [sorted(s10[2 * r:2 * r + 2, 2 * c:2 * c + 2].ravel()) for r in range(5) for c in range(5)]
check(8, "in a LUX square every 2x2 block holds four consecutive numbers", all(b == list(range(b[0], b[0] + 4)) and b[0] % 4 == 1 for b in blk),
      f"all 25 blocks of the order-10 square hold 4k+1 .. 4k+4")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f5f2ea")
for i, n in enumerate((3, 4, 5, 6, 7, 8, 9, 10)):
    a = fig.add_axes([0.01 + (i % 4) * 0.12, 0.52 - (i // 4) * 0.47, 0.11, 0.4])
    P = line(magic(n))
    a.plot(P[:, 0], P[:, 1], color=plt.cm.plasma(i / 8), lw=1.4)
    a.plot(*P[0], "o", color="#222", ms=4)
    a.set_xlim(-0.6, n - 0.4); a.set_ylim(-0.6, n - 0.4); a.set_aspect("equal"); a.axis("off")
    kind = "odd" if n % 2 else "4k" if n % 4 == 0 else "LUX"
    a.set_title(f"order {n} ({kind}) magic line", fontsize=9)
a = fig.add_axes([0.52, 0.3, 0.46, 0.66]); a.axis("off")
s = magic(6)
a.imshow((s - 1) / 35.0, cmap="YlGnBu", extent=(-0.5, 5.5, 5.5, -0.5))
for (r, cc), v in np.ndenumerate(s):
    a.text(cc, r, str(v), ha="center", va="center", fontsize=13, color="#fff" if v > 24 else "#111")
a.set_title("order 6 by Conway's LUX method: rows, columns and diagonals sum to 111", fontsize=11)
a = fig.add_axes([0.55, 0.05, 0.4, 0.2]); a.axis("off")
a.text(0, 0.6, f"Lo Shu: {lo_shu[0].tolist()}", fontsize=12, family="monospace")
a.text(0, 0.2, "constants n = 3..8: " + ", ".join(map(str, consts)), fontsize=12, family="monospace")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
