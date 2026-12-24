"""Nonograms (picross, griddlers): clues from a picture, a line solver, and a picture turned into a fair puzzle.

A nonogram gives, for every row and column, the lengths of its black runs in order. Solving it by hand is
line logic: look at one line, its clue and the cells already known, and fill in every cell that has the same
colour in every placement of the runs that fits. Batenburg and Kosters call one such step Settle and the
loop over all rows and columns until nothing changes FullSettle. A puzzle is "simple" if FullSettle solves
it from an empty grid; simple puzzles have exactly one solution and need no guessing.

Settle here is our own dynamic programme over (cells so far, runs so far): a forward table says which
prefixes can hold the first j runs, a backward table which suffixes can hold the rest, and a cell may be
white (or black) if some placement through it joins a feasible prefix to a feasible suffix.

Turning a picture into a puzzle (after Batenburg and Kosters' Generate / Adapt): threshold the grey picture,
then while FullSettle leaves cells unknown, add the one black pixel that leaves the fewest unknowns,
preferring dark pixels of the original. The result is a simple puzzle that still looks like the picture.

Run: python3 nonogram.py --out nonogram.png      (numpy + matplotlib, about 40 s)
"""
import argparse, sys, time
from functools import lru_cache
from itertools import product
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
ap.add_argument("--out", default="nonogram.png")
args = ap.parse_args()

def runs(line):
    """Clue of a 0/1 line: lengths of its black runs."""
    out, n = [], 0
    for v in line:
        if v: n += 1
        elif n: out.append(n); n = 0
    if n: out.append(n)
    return tuple(out)

def clues(img):
    return tuple(runs(r) for r in img), tuple(runs(c) for c in img.T)

@lru_cache(maxsize=None)
def settle(clue, known):
    """known: tuple of -1 (unknown), 0, 1. Returns the settled tuple, or None if no placement fits."""
    n, k = len(known), len(clue)
    can0 = [v != 1 for v in known]
    can1 = [v != 0 for v in known]
    # pre1[i] = number of cells in [0, i) that may be black (for run checks)
    bad1 = [0] * (n + 1)                                  # count of cells that must be white in [0, i)
    for i in range(n):
        bad1[i + 1] = bad1[i] + (0 if can1[i] else 1)
    def run_ok(s, L):                                      # cells [s, s + L) may all be black
        return s + L <= n and bad1[s + L] - bad1[s] == 0
    # f[i][j]: cells [0, i) can hold the first j runs, with cell i-1 ending a run or white
    f = [[False] * (k + 1) for _ in range(n + 1)]
    f[0][0] = True
    for i in range(1, n + 1):
        for j in range(k + 1):
            v = f[i - 1][j] and can0[i - 1]
            if not v and j > 0:
                L = clue[j - 1]; s = i - L
                if s >= 0 and run_ok(s, L):
                    v = (s == 0 and j == 1) or (s >= 1 and can0[s - 1] and f[s - 1][j - 1])
            f[i][j] = v
    # b[i][j]: cells [i, n) can hold runs j..k-1
    b = [[False] * (k + 1) for _ in range(n + 2)]
    b[n][k] = True
    for i in range(n - 1, -1, -1):
        for j in range(k, -1, -1):
            v = b[i + 1][j] and can0[i]
            if not v and j < k:
                L = clue[j]; e = i + L
                if run_ok(i, L):
                    v = (e == n and j == k - 1) or (e < n and can0[e] and b[e + 1][j + 1])
            b[i][j] = v
    if not f[n][k]:
        return None
    w = [False] * n
    for x in range(n):
        if can0[x]:
            w[x] = any(f[x][j] and b[x + 1][j] for j in range(k + 1))
    diff = [0] * (n + 1)
    for j in range(k):
        L = clue[j]
        for s in range(n - L + 1):
            if not run_ok(s, L):
                continue
            pre = (s == 0 and j == 0) or (s >= 1 and can0[s - 1] and f[s - 1][j])
            e = s + L
            post = (e == n and j == k - 1) or (e < n and can0[e] and b[e + 1][j + 1])
            if pre and post:
                diff[s] += 1; diff[e] -= 1
    out, acc = [], 0
    for x in range(n):
        acc += diff[x]
        blk = acc > 0
        if w[x] and blk: out.append(-1)
        elif w[x]: out.append(0)
        elif blk: out.append(1)
        else: return None
    return tuple(out)

def full_settle(rc, cc):
    """FullSettle from an empty grid. Returns (grid with -1 unknowns or None on contradiction, sweeps)."""
    R, C = len(rc), len(cc)
    g = np.full((R, C), -1, int)
    sweeps = 0
    while True:
        sweeps += 1
        before = g.copy()
        for r in range(R):
            s = settle(rc[r], tuple(g[r]))
            if s is None: return None, sweeps
            g[r] = s
        for c in range(C):
            s = settle(cc[c], tuple(g[:, c]))
            if s is None: return None, sweeps
            g[:, c] = s
        if (g == before).all() or (g >= 0).all():
            return g, sweeps

def brute_settle(clue, known):
    n = len(known); fits = []
    for bits in product((0, 1), repeat=n):
        if all(k < 0 or k == v for k, v in zip(known, bits)) and runs(bits) == clue:
            fits.append(bits)
    if not fits:
        return None
    A = np.array(fits)
    return tuple(int(A[0, x]) if (A[:, x] == A[0, x]).all() else -1 for x in range(n))

# 1. Settle equals brute-force enumeration on random lines with random known cells.
rng = np.random.default_rng(5)
agree = tot = 0; infeasible = 0
for _ in range(3000):
    n = int(rng.integers(1, 11))
    line = (rng.random(n) < rng.uniform(0.2, 0.8)).astype(int)
    clue = runs(line)
    if rng.random() < 0.15:                                   # sometimes a wrong clue, to test infeasibility
        clue = runs((rng.random(n) < 0.5).astype(int))
    known = tuple(int(line[x]) if rng.random() < 0.3 else -1 for x in range(n))
    a, bref = settle(clue, known), brute_settle(clue, known)
    tot += 1; agree += a == bref; infeasible += bref is None
check(1, "Settle = brute force", agree == tot, f"{agree}/{tot} random lines (length 1-10, {infeasible} with no fit) agree with enumerating every placement")

# 2. Textbook cases: overlap of a long run, an empty clue, a full line, a run pinned by a known cell.
cases = [((8,), (-1,) * 10, (-1, -1, 1, 1, 1, 1, 1, 1, -1, -1)),
         ((), (-1,) * 5, (0,) * 5), ((5,), (-1,) * 5, (1,) * 5),
         ((3, 1), (-1,) * 5, (1, 1, 1, 0, 1)),
         ((2,), (-1, -1, 1, -1, -1, -1, -1), (0, -1, 1, -1, 0, 0, 0))]
ok2 = all(settle(c, k) == want for c, k, want in cases)
check(2, "textbook line deductions", ok2, "run 8 of 10 fixes the middle 6; empty clue -> all white; 3 1 in 5 is forced; a known black pins run 2 to its reach")

# 3. Every 4 x 4 picture: unique when no other picture has the same clues; simple when FullSettle solves it.
keys = {}
imgs = [np.array(bits, int).reshape(4, 4) for bits in product((0, 1), repeat=16)]
cl = [clues(im) for im in imgs]
for key in cl:
    keys[key] = keys.get(key, 0) + 1
uniq = np.array([keys[k] == 1 for k in cl])
simp = np.zeros(len(imgs), bool); right = True
for t, (im, key) in enumerate(zip(imgs, cl)):
    g, _ = full_settle(*key)
    simp[t] = g is not None and (g >= 0).all()
    if simp[t]: right &= (g == im).all()
check(3, "4 x 4 exhaustive: simple implies unique", right and not (simp & ~uniq).any(),
      f"of 65536 pictures {uniq.sum()} ({100 * uniq.mean():.2f}%) have unique clues, {simp.sum()} ({100 * simp.mean():.2f}%) are simple; "
      f"every simple one solves back to its picture; {(uniq & ~simp).sum()} unique ones need more than line logic")

# 4. Random 6 x 6 at 50% black: share of simple puzzles against Batenburg-Kosters' exhaustive 70.76%.
N6 = 20000; s6 = 0
for _ in range(N6):
    im = (rng.random((6, 6)) < 0.5).astype(int)
    g, _ = full_settle(*clues(im))
    s6 += g is not None and (g >= 0).all()
p6 = s6 / N6; sig = (0.7076 * 0.2924 / N6) ** 0.5
check(4, "6 x 6 simple share matches the published count", abs(p6 - 0.7076) < 4 * sig,
      f"{100 * p6:.2f}% of {N6} random 6 x 6 pictures are simple; published 70.76% over all 2^36 (4 sigma = {400 * sig:.2f} points)")

# 5. FullSettle never sets a wrong cell: on random 15 x 15 pictures every settled cell equals the picture.
wrong = 0; solved15 = 0; unk = []
for _ in range(200):
    im = (rng.random((15, 15)) < 0.5).astype(int)
    g, _ = full_settle(*clues(im))
    wrong += int(((g >= 0) & (g != im)).sum())
    solved15 += (g >= 0).all(); unk.append((g < 0).mean())
check(5, "line logic is sound", wrong == 0,
      f"0 wrong cells in 200 random 15 x 15 grids; {solved15} fully solved, {100 * np.mean(unk):.1f}% of cells left unknown on average")

# 6. Density: on random 25 x 25 grids, dense pictures settle much further than half-black or sparse ones.
dens = {}
for d in (0.3, 0.5, 0.7, 0.8):
    fr = []
    for _ in range(40):
        im = (rng.random((25, 25)) < d).astype(int)
        g, _ = full_settle(*clues(im))
        fr.append((g >= 0).mean())
    dens[d] = float(np.mean(fr))
check(6, "dense pictures settle further than half-black ones", dens[0.8] > dens[0.5] and dens[0.7] > dens[0.5],
      ", ".join(f"{int(100 * d)}% black -> {100 * v:.1f}% of cells settled" for d, v in dens.items()))

# The picture: a crescent moon, a star and two hills, as a soft grey image on a 25 x 25 grid.
R = C = 25
yy, xx = np.mgrid[0:R, 0:C] + 0.5
moon = np.clip(5.2 - np.hypot(xx - 8.5, yy - 7.5), 0, 1) * np.clip(np.hypot(xx - 11.0, yy - 5.8) - 4.6, 0, 1)
ang = np.arctan2(yy - 6.5, xx - 19.5); rad = np.hypot(xx - 19.5, yy - 6.5)
star = np.clip(2.2 + 1.6 * np.cos(5 * ang) - rad, 0, 1)
hill = np.clip(yy - (17.5 + 3.0 * np.cos((xx - 6.0) / 4.0)), 0, 1)
hill = np.maximum(hill, np.clip(yy - (19.0 + 2.5 * np.cos((xx - 18.0) / 3.2)), 0, 1))
pr = np.random.default_rng(11)
tex = pr.random((R, C)) * 0.9 + 0.25 * np.sin(xx * 0.9 + yy * 0.5)       # speckled night sky and grass
dark = np.clip(0.85 * np.maximum.reduce([moon, star, hill]) + 0.6 * (tex > 0.95) + 0.2 * hill * (tex > 0.6), 0, 1)
bright = 1 - dark
start = (dark > 0.5).astype(int)

# Adapt: add the black pixel that leaves the fewest unknowns, preferring dark pixels.
cur = start.copy(); added = []; history = []
g, sw = full_settle(*clues(cur)); history.append(int((g < 0).sum()))
while (g < 0).any():
    cand = [(y, x) for y, x in zip(*np.where((g < 0) & (cur == 0)))]
    if not cand:
        cand = [(y, x) for y, x in zip(*np.where(cur == 0))]
    cand.sort(key=lambda p: bright[p]); cand = cand[:30]
    best = None
    for (y, x) in cand:
        cur[y, x] = 1
        gg, _ = full_settle(*clues(cur))
        cur[y, x] = 0
        score = int((gg < 0).sum()) + 8 * bright[y, x]
        if best is None or score < best[0]:
            best = (score, y, x)
    _, y, x = best
    cur[y, x] = 1; added.append((y, x))
    g, sw = full_settle(*clues(cur)); history.append(int((g < 0).sum()))
g0, sw0 = full_settle(*clues(start))
check(7, "thresholded picture is not a fair puzzle", (g0 < 0).any(),
      f"the plain threshold ({start.sum()} black of {R * C}) leaves {int((g0 < 0).sum())} cells that line logic cannot settle")
mb_add = np.mean([bright[p] for p in added]) if added else 0.0
check(8, "Adapt makes it simple with a few dark pixels", (g >= 0).all() and (g == cur).all() and 0 < len(added) <= 40 and mb_add < bright[start == 0].mean(),
      f"{len(added)} added black pixels (unknowns {' -> '.join(map(str, history))}); mean brightness of added pixels "
      f"{mb_add:.2f} vs {bright[start == 0].mean():.2f} for white pixels overall; agreement with threshold "
      f"{100 * (cur == start).mean():.1f}%")
check(9, "difficulty in sweeps is within the mn + 1 bound", 1 <= sw <= R * C + 1,
      f"the final puzzle needs {sw} sweeps of all rows and columns (bound {R * C + 1}); simple, so its solution is unique")

# Render: picture, threshold, final puzzle with clues, and the order in which cells settle.
order = np.full((R, C), 0)
rc, cc = clues(cur)
gg = np.full((R, C), -1); s = 0
while (gg < 0).any():
    s += 1
    for r in range(R): gg[r] = settle(rc[r], tuple(gg[r]))
    newly = (gg >= 0) & (order == 0); order[newly] = 2 * s - 1
    for c in range(C): gg[:, c] = settle(cc[c], tuple(gg[:, c]))
    newly = (gg >= 0) & (order == 0); order[newly] = 2 * s
fig = plt.figure(figsize=(16, 9.6), facecolor="#f4f1ea")
ax = fig.add_axes([0.02, 0.52, 0.22, 0.40]); ax.imshow(bright, cmap="gray", vmin=0, vmax=1); ax.set_title("grey picture"); ax.axis("off")
ax = fig.add_axes([0.02, 0.06, 0.22, 0.40]); vis = np.where(start == 1, 0.0, 1.0); vis = np.stack([vis] * 3, -1)
for (y, x) in zip(*np.where(g0 < 0)): vis[y, x] = (0.95, 0.55, 0.45)
ax.imshow(vis); ax.set_title(f"threshold: {int((g0 < 0).sum())} cells line logic can't settle (red)"); ax.axis("off")
ax = fig.add_axes([0.27, 0.06, 0.40, 0.86])
img = np.where(cur == 1, 0.12, 0.98); img = np.stack([img] * 3, -1)
for (y, x) in added: img[y, x] = (0.80, 0.25, 0.30)
ax.imshow(img, extent=(0, C, R, 0))
for i in range(R + 1):
    lw = 1.2 if i % 5 == 0 else 0.4
    ax.plot([0, C], [i, i], color="#888", lw=lw); ax.plot([i, i], [0, R], color="#888", lw=lw)
for r in range(R):
    ax.text(-0.4, r + 0.5, " ".join(map(str, rc[r])) or "0", ha="right", va="center", fontsize=7)
for c in range(C):
    ax.text(c + 0.5, -0.4, "\n".join(map(str, cc[c])) or "0", ha="center", va="bottom", fontsize=7)
ax.set_xlim(-9, C); ax.set_ylim(R, -9); ax.axis("off")
ax.set_title(f"25 x 25 puzzle: unique, solvable by line logic; {len(added)} pixels added (red)", pad=4)
ax = fig.add_axes([0.71, 0.52, 0.27, 0.40]); im = ax.imshow(order, cmap="viridis")
ax.set_title(f"half-sweep in which each cell settles ({sw} sweeps)"); ax.axis("off"); fig.colorbar(im, ax=ax, fraction=0.046)
ax = fig.add_axes([0.74, 0.08, 0.24, 0.36]); ds = list(dens)
ax.plot([100 * d for d in ds], [100 * dens[d] for d in ds], "o-", color="#2b6cb0")
ax.set_xlabel("% black, random 25 x 25"); ax.set_ylabel("% cells settled by line logic"); ax.set_title("density and line logic")
ax.grid(alpha=0.3)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(10, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}, {time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
