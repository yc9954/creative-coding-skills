"""Quipu (khipu): Inca knot records, with a base-10 knot encoder, a cord reader, sum cords, and a drawing.

From the Wikipedia article: each digit is a cluster of knots at a fixed height, units at the bottom; tens and higher
use simple overhand knots (40 = four simple knots in the tens place); units 2-9 use one long knot with that many
turns, units 1 a figure-eight knot; zero is the absence of knots; the distinctive unit knots mark where a number
ends, so one cord can hold several numbers; a cord may hold the sum of the next n cords, and some hold sums of
sums. Leslie Leland Locke first showed the base-10 positional reading.

Our version (own code): knots as (place, kind, count) records, a reader that splits a cord at unit knots, a
synthetic quipu with sum cords and a sum of sums, and a matplotlib drawing of the cords and knots. No real
museum quipu data is used; reading real cords is untested.

Run: python3 quipu.py --out quipu.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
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
ap.add_argument("--out", default="quipu.png")
args = ap.parse_args()


def encode(n):
    """Knots from the top of the cord down: (place, kind, count). kind S = simple knots, L = long knot, E = figure eight."""
    digits = [int(c) for c in str(n)]
    places = list(range(len(digits) - 1, -1, -1))
    knots = []
    for d, p in zip(digits, places):
        if d == 0:
            continue                                         # zero: no knots in that place
        if p > 0:
            knots.append((p, "S", d))
        elif d == 1:
            knots.append((0, "E", 1))
        else:
            knots.append((0, "L", d))
    return knots

def decode(knots):
    return sum(c * 10 ** p for p, kind, c in knots)

def to_symbols(knots):
    """What a reader sees going down the cord, without place labels: S x c, L(c), E."""
    return [("S", c) if k == "S" else (k, c) for _, k, c in knots]

def read_cord(symbols):
    """Split a cord holding several numbers at the unit knots; the knots above a unit knot belong to that number."""
    nums, cur = [], []
    for kind, c in symbols:
        cur.append((kind, c))
        if kind in "LE":
            higher = [x for x in cur[:-1]]
            val = (1 if kind == "E" else c)
            for i, (_, cc) in enumerate(reversed(higher), start=1):
                val += cc * 10 ** i                          # assumes no zero digit between clusters
            nums.append(val); cur = []
    return nums, cur

# [1] round trip for every number 0..99999 with places known
check(1, "every number 0..99999 encodes and decodes back", all(decode(encode(n)) == n for n in range(100000)),
      f"e.g. 40 -> {encode(40)}, 731 -> {encode(731)}, 0 -> {encode(0)}")

# [2] knot vocabulary: units use only L (2..9 turns) or E; higher places only S
units = {encode(d)[-1][1:] for d in range(1, 10)}
higher = {encode(d * 10)[0][1:] for d in range(1, 10)}
check(2, "units use a figure-eight for 1 and a long knot with 2..9 turns; higher places use 1..9 simple knots",
      units == {("E", 1)} | {("L", d) for d in range(2, 10)} and higher == {("S", d) for d in range(1, 10)},
      f"{len(units)} distinct unit knots, {len(higher)} distinct higher clusters")

# [3] several numbers on one cord: the unit knots mark the ends
rng = np.random.default_rng(11)
def no_inner_zero_and_nonzero_units(n):
    s = str(n)
    return "0" not in s
pool = [n for n in range(1, 10000) if no_inner_zero_and_nonzero_units(n)]
trials_ok = 0
for _ in range(1000):
    nums = list(rng.choice(pool, rng.integers(2, 6)))
    cord = [s for n in nums for s in to_symbols(encode(int(n)))]
    got, rest = read_cord(cord)
    trials_ok += (got == [int(n) for n in nums] and not rest)
check(3, "a cord with 2..5 numbers splits correctly at the unit knots", trials_ok == 1000,
      f"{trials_ok}/1000 random cords read back (numbers without zero digits)")

# [4] without spacing, a zero units digit hides the end of a number
amb_a = [s for n in (40, 3) for s in to_symbols(encode(n))]
amb_b = to_symbols(encode(43))
check(4, "a zero in the units place hides the boundary unless spacing shows the places", amb_a == amb_b,
      f"40 then 3 reads as the same knots as 43: {amb_a}; the gaps between places carry that information on a real cord")

# [5] a synthetic quipu: groups of pendant cords, each group with a sum cord, and a sum of sums
groups = [list(rng.integers(5, 400, 5)) for _ in range(4)]
sums = [int(sum(g)) for g in groups]
grand = sum(sums)
cords = []
for g, s in zip(groups, sums):
    cords.append(("sum", s)); cords += [("pendant", int(v)) for v in g]
cords.append(("grand", grand))
enc = [(kind, encode(v)) for kind, v in cords]
dec = [(kind, decode(k)) for kind, k in enc]
ok5 = True; i = 0
read_sums = []
while i < len(dec) - 1:
    kind, s = dec[i]
    pend = [v for _, v in dec[i + 1:i + 6]]
    ok5 &= kind == "sum" and s == sum(pend); read_sums.append(s); i += 6
ok5 &= dec[-1][1] == sum(read_sums)
check(5, "each sum cord equals the next 5 pendants and the last cord is the sum of sums", ok5,
      f"group sums {sums}, grand total {grand}")

# [6] the sum cords catch single-digit copying errors
caught = 0; trials = 2000
for _ in range(trials):
    gi, pi = rng.integers(0, 4), rng.integers(0, 5)
    v = groups[gi][pi]; s = str(int(v)); pos = rng.integers(0, len(s))
    new = int(s[:pos] + str((int(s[pos]) + rng.integers(1, 10)) % 10) + s[pos + 1:])
    caught += (sum(groups[gi]) - v + new) != sums[gi]
check(6, "every single-digit error on a pendant breaks its sum cord", caught == trials, f"{caught}/{trials} random digit changes detected")

# [7] knot count: one knot per unit digit, d knots per higher digit
def knot_count(n):
    return sum(c if k == "S" else 1 for _, k, c in encode(n))
check(7, "the number of knots is the sum of the higher digits, plus one knot when the units digit is not zero",
      all(knot_count(n) == sum(int(c) for c in str(n)[:-1]) + (1 if n % 10 else 0) for n in range(1, 20000)),
      f"731 needs {knot_count(731)} knots (7 + 3 simple, one figure-eight)")

# [8] a number's knots stay within its place band: placement is monotone down the cord
check(8, "knots run from the highest place at the top to the units at the bottom", all(
      [p for p, _, _ in encode(n)] == sorted([p for p, _, _ in encode(n)], reverse=True) for n in range(1, 100000, 7)),
      "so reading top to bottom gives the digits in order")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#efe6d4")
ax = fig.add_axes([0.02, 0.04, 0.96, 0.92]); ax.set_facecolor("#efe6d4"); ax.axis("off")
ax.plot([0, len(cords) + 1], [0, 0], color="#5a3e22", lw=7, solid_capstyle="round")
palette = ["#b5651d", "#2e6f40", "#7a3b69", "#2b5c8a"]
PLACE_Y = {3: -0.8, 2: -2.4, 1: -4.0, 0: -5.8}
def draw_knots(x, knots, col):
    for p, kind, c in knots:
        y0 = PLACE_Y[p]
        if kind == "S":
            for j in range(c):
                ax.add_patch(plt.Circle((x, y0 - j * 0.16), 0.075, color="#2b1d0e"))
        elif kind == "L":
            ax.add_patch(plt.Rectangle((x - 0.13, y0 - 0.12 * c), 0.26, 0.12 * c + 0.12, color="#2b1d0e"))
            for j in range(c):
                ax.plot([x - 0.13, x + 0.13], [y0 - 0.12 * j, y0 - 0.12 * j - 0.06], color="#efe6d4", lw=0.8)
        else:
            ax.add_patch(plt.Circle((x, y0 + 0.1), 0.1, fill=False, ec="#2b1d0e", lw=2.5))
            ax.add_patch(plt.Circle((x, y0 - 0.1), 0.1, fill=False, ec="#2b1d0e", lw=2.5))
for i, ((kind, v), (_, k)) in enumerate(zip(cords, enc)):
    x = i + 1
    col = "#c9a227" if kind == "grand" else palette[min(i // 6, 3)]
    lw = 5 if kind != "pendant" else 3
    ax.plot([x, x], [0, -7], color=col, lw=lw, solid_capstyle="round")
    draw_knots(x, k, col)
    ax.text(x, -7.5, str(v), ha="center", fontsize=9, color="#2b1d0e", rotation=90 if v > 999 else 0)
    if kind != "pendant":
        ax.text(x, 0.4, "sum" if kind == "sum" else "total", ha="center", fontsize=8, color="#2b1d0e")
for p, y in PLACE_Y.items():
    ax.text(-0.3, y, ["units", "tens", "hundreds", "thousands"][p], ha="right", va="center", fontsize=9, color="#5a3e22")
ax.set_xlim(-1.8, len(cords) + 1.5); ax.set_ylim(-8.4, 1.2)
ax.set_title("a synthetic quipu: four groups of five pendants, each led by its sum cord, and a sum of sums at the end",
             fontsize=12, color="#2b1d0e")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
