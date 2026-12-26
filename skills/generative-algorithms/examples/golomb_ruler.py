"""Golomb rulers: marks whose pairwise distances are all different, found by search and drawn as rulers and beams.

From the Wikipedia article: a Golomb ruler has marks at integers with no distance repeated; its order is the number
of marks and its length the largest distance; a perfect ruler measures every distance up to its length, and none
exists with five or more marks; the article tabulates optimal rulers (lengths 0, 1, 3, 6, 11, 17, 25, 34, 44, 55,
72, 85, 106, 127 for orders 1..14) and names the Erdos-Turan construction for odd primes, and uses such as radio
frequency selection against intermodulation and antenna placement in synthesis arrays.

Our version (own code): a branch-and-bound search with a bitmask of used distances, an exhaustive perfect-ruler
test, the Erdos-Turan marks 2pk + (k^2 mod p) (the standard formula; the article names the construction but does
not print it), and the beam pattern of antennas placed on a ruler.

Run: python3 golomb_ruler.py --out golomb_ruler.png      (numpy + matplotlib, under a minute)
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
ap.add_argument("--out", default="golomb_ruler.png")
args = ap.parse_args()

TABLE = {1: [0], 2: [0, 1], 3: [0, 1, 3], 4: [0, 1, 4, 6], 5: [0, 1, 4, 9, 11], 6: [0, 1, 4, 10, 12, 17],
         7: [0, 1, 4, 10, 18, 23, 25], 8: [0, 1, 4, 9, 15, 22, 32, 34], 9: [0, 1, 5, 12, 25, 27, 35, 41, 44],
         10: [0, 1, 6, 10, 23, 26, 34, 41, 53, 55], 11: [0, 1, 4, 13, 28, 33, 47, 54, 64, 70, 72],
         12: [0, 2, 6, 24, 29, 40, 43, 55, 68, 75, 76, 85], 13: [0, 2, 5, 25, 37, 43, 59, 70, 85, 89, 98, 99, 106],
         14: [0, 4, 6, 20, 35, 52, 59, 77, 78, 86, 89, 99, 122, 127]}
LENGTHS = [0, 1, 3, 6, 11, 17, 25, 34, 44, 55, 72, 85, 106, 127]

def diffs(marks):
    return [b - a for a, b in itertools.combinations(sorted(marks), 2)]

def is_golomb(marks):
    d = diffs(marks)
    return len(d) == len(set(d))

def search(n, L):
    """Is there a Golomb ruler with n marks and length exactly L? Marks 0 and L are fixed."""
    if n == 1:
        return [0] if L == 0 else None
    best = None
    def go(marks, used):
        nonlocal best
        k = len(marks)
        if k == n - 1:                                     # distances to L were reserved as marks were placed
            best = marks + [L]
            return True
        last = marks[-1]
        rem = n - 1 - k                                      # marks still to place before L
        for x in range(last + 1, L - rem + 1):
            new = [x - m for m in marks]
            if any(used >> d & 1 for d in new) or (L - x) in new or used >> (L - x) & 1:
                continue
            u = used
            for d in new:
                u |= 1 << d
            u |= 1 << (L - x)
            if go(marks + [x], u):
                return True
        return False
    go([0], 1 << L)
    return best

def optimal_length(n):
    L = n * (n - 1) // 2
    while True:
        r = search(n, L)
        if r:
            return L, r
        L += 1

# [1] the article's table rulers are Golomb with the stated lengths
check(1, "the article's optimal rulers for orders 1..14 are Golomb with the stated lengths",
      all(is_golomb(m) and max(m) == LENGTHS[n - 1] and len(m) == n for n, m in TABLE.items()),
      f"lengths {[max(m) for m in TABLE.values()]}")

# [2] branch-and-bound finds the same optimal lengths
found = {}
for n in range(1, 11):
    found[n] = optimal_length(n)
check(2, "search reproduces the optimal lengths for orders 1..10", [found[n][0] for n in found] == LENGTHS[:10],
      f"lengths {[found[n][0] for n in found]} in {time.time() - T0:.0f} s; order 10 ruler found: {found[10][1]}")

# [3] perfect rulers: orders 2..4 measure every distance, orders 5 and 6 cannot
def perfect(m):
    return sorted(diffs(m)) == list(range(1, max(m) + 1))
perf_small = all(perfect(TABLE[n]) for n in (2, 3, 4))
none56 = True
for n in (5, 6):
    L = n * (n - 1) // 2
    for mid in itertools.combinations(range(1, L), n - 2):
        if perfect((0,) + mid + (L,)):
            none56 = False
check(3, "perfect rulers exist for orders 2..4 and not for 5 or 6", perf_small and none56,
      "every mark set of length 10 (order 5) and 15 (order 6) tried exhaustively")

# [4] Erdos-Turan rulers for odd primes
def erdos_turan(p):
    return sorted(2 * p * k + (k * k) % p for k in range(p))
et = {p: is_golomb(erdos_turan(p)) for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)}
check(4, "Erdos-Turan marks 2pk + (k^2 mod p) are Golomb for odd primes up to 31", all(et.values()),
      f"p -> length: {[(p, max(erdos_turan(p))) for p in (3, 7, 13, 31)]}; optimal order-7 length is 25 vs Erdos-Turan {max(erdos_turan(7))}")

# [5] mirror images and shifts stay Golomb
check(5, "a mirrored or shifted ruler is still Golomb", all(is_golomb([max(m) - x for x in m]) and is_golomb([x + 5 for x in m]) for m in TABLE.values()),
      "distances do not change under reflection or translation")

# [6] frequency planning: distinct differences means no a + b = c + d among the channels (no repeated sum)
def sums_distinct(m):
    s = [a + b for a, b in itertools.combinations_with_replacement(m, 2)]
    return len(s) == len(set(s))
check(6, "Golomb marks also have all pairwise sums distinct (no third-order intermodulation hits)", all(sums_distinct(m) for m in TABLE.values())
      and not sums_distinct(list(range(0, 15, 3))), "a - c = d - b is the same equation as a + b = c + d; an evenly spaced set fails")

# [7] antenna arrays: Golomb placement avoids the grating lobes of an evenly spaced sparse array with the same span
def beam(pos, u):
    pos = np.asarray(pos, float)
    return np.abs(np.exp(1j * np.pi * np.outer(u, pos)).sum(1)) / len(pos)
u = np.linspace(-1, 1, 4001)                                 # sin(angle), element unit = half a wavelength
g = TABLE[10]
even = np.linspace(0, 55, 10)                                # 10 elements, same 55-unit span
main = np.abs(u) > 2.2 / 55                                  # outside the main lobe
psl_g, psl_e = beam(g, u)[main].max(), beam(even, u)[main].max()
check(7, "a Golomb array has lower peak sidelobes than an evenly spaced sparse array of the same span", psl_g < 0.6 and psl_e > 0.95,
      f"peak sidelobe {psl_g:.2f} vs {psl_e:.2f} (grating lobe) for 10 elements over 55 half-wavelengths")

# [8] the co-array (set of differences) of a Golomb ruler has no repeated baseline
check(8, "an order-n ruler gives n(n-1)/2 distinct baselines, the most possible", all(len(set(diffs(m))) == n * (n - 1) // 2 for n, m in TABLE.items()),
      f"order 14: {len(set(diffs(TABLE[14])))} baselines out of a length of 127")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f6f3ec")
a = fig.add_axes([0.03, 0.42, 0.55, 0.54]); a.axis("off")
cm = plt.get_cmap("viridis")
for n in range(2, 15):
    m = TABLE[n]; y = 15 - n
    a.plot([0, max(m)], [y, y], color="#333", lw=1)
    for x in m:
        a.plot([x, x], [y - 0.3, y + 0.3], color=cm(n / 15), lw=2.2)
    a.text(-3, y, f"{n}", ha="right", va="center", fontsize=9)
a.set_xlim(-6, 130); a.set_title("optimal Golomb rulers, orders 2 to 14 (no distance repeats on any row)", fontsize=11)
a = fig.add_axes([0.62, 0.42, 0.36, 0.54]); a.axis("off")
m = TABLE[7]
a.plot([0, 25], [0, 0], color="#333", lw=1.5)
for x in m:
    a.plot([x, x], [-0.6, 0.6], color="#222", lw=2)
for (p, q), c in zip(itertools.combinations(m, 2), plt.get_cmap("hsv")(np.linspace(0, 0.9, 21))):
    t = np.linspace(0, np.pi, 50); r = (q - p) / 2
    a.plot((p + q) / 2 + r * np.cos(t), 0.6 + r * np.sin(t) * 0.8, color=c, lw=1.3)
a.set_xlim(-1, 26); a.set_aspect("equal"); a.set_title("order 7: all 21 distances drawn as arcs, each a different width", fontsize=11)
a = fig.add_axes([0.06, 0.07, 0.9, 0.28])
a.plot(u, 20 * np.log10(beam(even, u) + 1e-6), color="#c0392b", lw=1, label="10 evenly spaced elements (span 55)")
a.plot(u, 20 * np.log10(beam(g, u) + 1e-6), color="#1f6feb", lw=1.2, label="10 elements on the order-10 Golomb ruler")
a.set_ylim(-30, 1); a.set_xlabel("sin(angle)"); a.set_ylabel("dB"); a.legend(loc="lower right", fontsize=9)
a.set_title("antenna beam patterns: the Golomb array has no grating lobes", fontsize=11)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
