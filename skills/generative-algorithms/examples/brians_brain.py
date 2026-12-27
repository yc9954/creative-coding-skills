"""Brian's Brain: a three-state cellular automaton where almost everything flies, with a census of small seeds.

From the Wikipedia article on Brian's Brain (devised by Brian Silverman, close to his Seeds rule): cells are on, dying
or off (firing, refractory, ready); an off cell turns on when exactly two of its eight Moore neighbours are on, every
on cell becomes dying, and dying cells become off; dying cells do not count as on and block births. The page says
almost every pattern is a spaceship, many are rakes, a 2 x 2 block grows into an expanding diamond bounded by four
diagonal waves at the speed of light, and oscillators exist, for example one of four on and four dying cells with
period 3.

Our version (own code, numpy): we test those claims by running them. A census runs all 3^9 = 19683 fillings of a
3 x 3 seed; a batched search over all 900900 ways to put 4 on and 4 dying cells in a 4 x 4 box looks for period-3
oscillators; a random soup is compared with Seeds (the same birth rule with no dying state). The soup and the poster
use a wrapping board; every measurement of a single pattern uses a zero-padded board so nothing comes back round.

Run: python3 brians_brain.py --out brians_brain.png      (numpy + matplotlib, about a minute)
"""
import argparse, collections, itertools, sys, time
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
ap.add_argument("--out", default="brians_brain.png")
args = ap.parse_args()

OFF, ON, DY = 0, 1, 2
def neighbours(on, wrap):
    if wrap:
        return sum(np.roll(np.roll(on, dy, -2), dx, -1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0))
    p = np.pad(on, [(0, 0)] * (on.ndim - 2) + [(1, 1), (1, 1)])
    H, W = on.shape[-2:]
    return sum(p[..., 1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0))
def brain(g, wrap=False):
    n = neighbours((g == ON).astype(np.int8), wrap)
    o = np.zeros_like(g); o[g == ON] = DY; o[(g == OFF) & (n == 2)] = ON
    return o
def seeds(g, wrap=True):
    n = neighbours((g == ON).astype(np.int8), wrap)
    o = np.zeros_like(g); o[(g == OFF) & (n == 2)] = ON
    return o

# [1] the rule on single cells
def centre(on_n, dy_n):
    g = np.zeros((3, 3), int); ring = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0)]
    for k in range(on_n): g[ring[k]] = ON
    for k in range(dy_n): g[ring[on_n + k]] = DY
    return int(brain(g)[1, 1])
r1 = [centre(k, 0) for k in range(5)]
r1b = centre(2, 2)                                            # two on plus two dying neighbours still makes a birth
g1 = brain(np.array([[ON, DY, OFF]]))[0].tolist()
d = np.zeros((3, 3), int); d[1, 1] = DY; d[0, 0] = d[0, 1] = ON
check(1, "off turns on with exactly 2 on neighbours (dying ones don't count); on -> dying -> off; dying blocks a birth",
      r1 == [OFF, OFF, ON, OFF, OFF] and r1b == ON and g1 == [DY, OFF, OFF] and brain(d)[1, 1] == OFF,
      f"centre after 0..4 on neighbours {r1}; with 2 on + 2 dying {r1b}; on, dying, off -> {g1}; a dying cell with 2 on neighbours -> {int(brain(d)[1, 1])}")

# [2] the 2-on + 2-dying ship moves one cell per tick (the speed of light)
g = np.zeros((20, 60), int); g[9:11, 5] = DY; g[9:11, 6] = ON
xs = []
for t in range(30):
    g = brain(g); xs.append(int(np.nonzero(g == ON)[1].mean()))
check(2, "two on cells with two dying cells behind them fly at one cell per tick", np.all(np.diff(xs) == 1) and (g == ON).sum() == 2 and (g == DY).sum() == 2,
      f"on-cell column per tick {xs[:5]}... -> {xs[-1]}, still 2 on + 2 dying")

# [3] a 2 x 2 block grows into a diamond whose L1 radius grows by one each tick
N = 260
g = np.zeros((N, N), int); g[129:131, 129:131] = ON
rad, onc = [], []
for t in range(1, 101):
    g = brain(g)
    ys, xs_ = np.nonzero(g); rad.append(float((np.abs(ys - 129.5) + np.abs(xs_ - 129.5)).max())); onc.append(int((g == ON).sum()))
diamond = g.copy()
ok3 = all(r == t + 1 for t, r in zip(range(1, 101), rad)) and all(c == 4 * t + 4 for t, c in zip(range(1, 101), onc))
check(3, "a 2 x 2 block becomes a diamond: L1 radius t + 1 and 4t + 4 on cells at tick t", ok3, f"tick 10/40/100: radius {rad[9]:.0f}/{rad[39]:.0f}/{rad[99]:.0f}, on cells {onc[9]}/{onc[39]}/{onc[99]}")

# [4] census of all 3^9 3 x 3 seeds on a 120 x 120 padded board for 50 ticks
def fate(seed, N=120, T=50):
    g = np.zeros((N, N), int); g[N // 2:N // 2 + 3, N // 2:N // 2 + 3] = seed
    hist = []
    for t in range(T):
        g = brain(g)
        if not g.any():
            return ("dies",)
        ys, xs_ = np.nonzero(g)
        if ys.min() == 0 or xs_.min() == 0 or ys.max() == N - 1 or xs_.max() == N - 1:
            return ("reaches the edge",)
        hist.append(g)
    a = hist[-1]; ya, xa = np.nonzero(a)
    for p in range(1, 20):
        b = hist[-1 - p]; yb, xb = np.nonzero(b)
        if len(ya) != len(yb): continue
        dy, dx = int(ya.min() - yb.min()), int(xa.min() - xb.min())
        if np.array_equal(np.roll(np.roll(b, dy, 0), dx, 1), a):
            return ("still life" if (p, dy, dx) == (1, 0, 0) else "oscillator" if (dy, dx) == (0, 0) else "ship", p, (dy, dx))
    return ("no repeat within 19 ticks",)
census = collections.Counter(); example = {}
for bits in itertools.product([0, 1, 2], repeat=9):
    f = fate(np.array(bits).reshape(3, 3))
    census[f] += 1; example.setdefault(f, bits)
kinds = collections.Counter(f[0] for f in census.elements())
ships = {f: n for f, n in census.items() if f[0] == "ship"}
check(4, "census of 19683 3 x 3 seeds: no still life or oscillator; most survivors settle into one translating ship",
      kinds["still life"] == 0 and kinds["oscillator"] == 0 and kinds["ship"] > kinds["no repeat within 19 ticks"],
      ", ".join(f"{k} {v}" for k, v in kinds.most_common()))

# [5] ship speeds in the census
speed = lambda f: (max(abs(f[2][0]), abs(f[2][1])) / f[1], "diagonal" if f[2][0] and f[2][1] else "orthogonal")
by_dir = collections.defaultdict(list)
for f, n in ships.items():
    by_dir[(f[1], tuple(sorted(map(abs, f[2]))))].append(n)
check(5, "every ship flies at c orthogonally or c/4 diagonally, with equal counts in all four directions",
      all(speed(f) in ((1.0, "orthogonal"), (0.25, "diagonal")) for f in ships) and all(len(v) == 4 and len(set(v)) == 1 for v in by_dir.values()),
      "; ".join(f"period {f[1]} step {f[2]}: {n} seeds" for f, n in sorted(ships.items())))

# [6] the period-3 oscillator: search every 4 on + 4 dying filling of a 4 x 4 box
combos = [(a, b) for a in itertools.combinations(range(16), 4) for b in itertools.combinations([c for c in range(16) if c not in a], 4)]
osc3, osc12 = [], 0
for s in range(0, len(combos), 100000):
    ch = combos[s:s + 100000]; B = len(ch)
    w = np.zeros((B, 16), np.int8)
    w[np.arange(B)[:, None], np.array([c[0] for c in ch])] = ON
    w[np.arange(B)[:, None], np.array([c[1] for c in ch])] = DY
    g = np.zeros((B, 10, 10), np.int8); g[:, 3:7, 3:7] = w.reshape(B, 4, 4)
    g1 = brain(g); g2 = brain(g1); g3 = brain(g2)
    osc12 += int(np.all(g1 == g, axis=(1, 2)).sum() + np.all(g2 == g, axis=(1, 2)).sum())
    for i in np.nonzero(np.all(g3 == g, axis=(1, 2)))[0]:
        osc3.append(g[i, 3:7, 3:7].copy())
check(6, "of 900900 fillings with 4 on and 4 dying cells in a 4 x 4 box, some return after 3 ticks and none after 1 or 2",
      len(osc3) > 0 and osc12 == 0, f"{len(osc3)} period-3 fillings (phases and turns of the oscillator), {osc12} of period 1 or 2")

# [7] random soup on a 256 x 256 torus: activity stays alive but sparse, much sparser than Seeds
rng = np.random.default_rng(1)
soup0 = (rng.random((256, 256)) < 0.1).astype(np.int8)
fr = {}
for name, f in (("brain", lambda g: brain(g, True)), ("seeds", seeds)):
    g = soup0.copy(); s = []
    for t in range(400):
        g = f(g); s.append(float((g == ON).mean()))
    fr[name] = (np.mean(s[200:]), min(s), g)
check(7, "a 10% soup keeps firing for 400 ticks; with the dying state the on fraction is far lower than in Seeds",
      fr["brain"][1] > 0.01 and fr["seeds"][0] > 4 * fr["brain"][0],
      f"on fraction, ticks 200-400: Brian's Brain {fr['brain'][0]:.3f} (never below {fr['brain'][1]:.3f}), Seeds {fr['seeds'][0]:.3f}")

# [8] in the soup every dying cell is a cell that was on one tick earlier, so dying = on(t-1) exactly
g = soup0.copy(); diff = 0
for t in range(50):
    prev = g; g = brain(g, True); diff += int(((g == DY) != (prev == ON)).sum())
check(8, "dying cells are exactly last tick's on cells (refractory period of one tick)", diff == 0, f"{diff} mismatching cells over 50 ticks")

# ---------- render ----------
COL = np.array([[0.04, 0.04, 0.07], [0.95, 0.95, 1.0], [0.25, 0.45, 0.95]])
fig = plt.figure(figsize=(16, 9), facecolor="#0b0c10")
ax = fig.add_axes([0.01, 0.03, 0.5, 0.9]); ax.imshow(COL[fr["brain"][2]], interpolation="nearest"); ax.set_axis_off()
ax.set_title("Brian's Brain soup, tick 400 (white on, blue dying)", color="#ddd", fontsize=11)
ax = fig.add_axes([0.52, 0.45, 0.24, 0.48]); ax.imshow(COL[diamond[25:235, 25:235]], interpolation="nearest"); ax.set_axis_off()
ax.set_title("2 x 2 block at tick 100", color="#ddd", fontsize=10)
ax = fig.add_axes([0.77, 0.45, 0.22, 0.48]); ax.imshow(COL[fr["seeds"][2][:128, :128]], interpolation="nearest"); ax.set_axis_off()
ax.set_title("Seeds, same soup, tick 400", color="#ddd", fontsize=10)
osc = osc3[0]
for k in range(3):
    a = fig.add_axes([0.53 + k * 0.08, 0.2, 0.07, 0.15]); a.imshow(COL[osc], interpolation="nearest"); a.set_axis_off()
    a.set_title(f"oscillator t={k}", color="#ddd", fontsize=8)
    osc = brain(np.pad(osc, 2))[2:-2, 2:-2]
shipseed = np.array(next(b for f, b in example.items() if f[0] == "ship" and f[1] == 4)).reshape(3, 3)
a = fig.add_axes([0.79, 0.2, 0.07, 0.15]); a.imshow(COL[shipseed], interpolation="nearest"); a.set_axis_off(); a.set_title("c/4 ship seed", color="#ddd", fontsize=8)
fig.text(0.53, 0.08, "census of 19683 3x3 seeds: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()), color="#ccc", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
