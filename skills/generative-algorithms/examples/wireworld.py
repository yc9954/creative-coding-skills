"""Wireworld: electrons running on drawn wires, with clocks, fan-out, an OR junction and diodes found by search.

From the Wikipedia article on Wireworld: four states (empty, electron head, electron tail, conductor); empty stays
empty, a head becomes a tail, a tail becomes conductor, and a conductor becomes a head when exactly one or two of its
Moore neighbours are heads; proposed by Brian Silverman in 1987 (Phantom Fish Tank); it can build logic gates and a
Turing-complete computer. The page as read describes no particular gate, so every device here is our own design,
checked by running it.

Our version (own code, numpy): a vectorised update summing the 8 shifted neighbour grids on a zero-padded board. We measure electron speed,
loop clocks, head-on collisions, fan-out and a Y junction, and we search all 512 fillings of a 3 x 3 window in a wire
for shapes that pass electrons one way only.

Run: python3 wireworld.py --out wireworld.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="wireworld.png")
args = ap.parse_args()

E, HD, TL, C = 0, 1, 2, 3
def step(g):
    h = np.pad((g == HD).astype(np.int8), 1)                  # zero border: the board does not wrap round
    Hh, Ww = g.shape
    n = sum(h[1 + dy:1 + dy + Hh, 1 + dx:1 + dx + Ww] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0))
    out = g.copy()
    out[g == HD] = TL; out[g == TL] = C
    out[(g == C) & ((n == 1) | (n == 2))] = HD
    return out
def fire(g, y, x, back):
    """Put an electron at (y, x) with its tail at back (dy, dx), so it runs away from the tail."""
    g = g.copy(); g[y, x] = HD; g[y + back[0], x + back[1]] = TL; return g

# [1] the rules on single cells
def single(nheads):
    g = np.zeros((3, 3), int); g[1, 1] = C
    for k, (y, x) in enumerate([(0, 0), (0, 1), (0, 2), (1, 0)][:nheads]):
        g[y, x] = HD
    return step(g)[1, 1]
res1 = {k: int(single(k)) for k in range(5)}
g = np.array([[HD, TL, E]]); g2 = step(g)
check(1, "conductor becomes a head with 1 or 2 head neighbours only; head -> tail -> conductor", res1 == {0: C, 1: HD, 2: HD, 3: C, 4: C} and list(g2[0]) == [TL, C, E],
      f"centre after 0..4 head neighbours: {list(res1.values())}; head, tail, empty -> {[int(v) for v in g2[0]]}")

# [2] one cell per tick along straight and diagonal wires
def travel(path):
    g = np.zeros((40, 40), int)
    for y, x in path:
        g[y, x] = C
    g = fire(g, *path[1], (path[0][0] - path[1][0], path[0][1] - path[1][1]))
    pos = []
    for t in range(len(path) - 3):
        g = step(g)
        pos.append(next(i for i, p in enumerate(path) if g[p] == HD))
    return pos
straight = [(5, x) for x in range(2, 32)]
diag = [(2 + i, 2 + i) for i in range(30)]
ps, pd = travel(straight), travel(diag)
check(2, "electrons move one cell per tick, straight or diagonal", np.all(np.diff(ps) == 1) and np.all(np.diff(pd) == 1), f"straight positions {ps[:6]}..., diagonal {pd[:6]}...")

# [3] a loop is a clock: an electron going round a loop of length P feeds pulses into a wire every P ticks
def clock(P_side):
    g = np.zeros((30, 60), int)
    loop = [(5, x) for x in range(5, 5 + P_side)] + [(y, 5 + P_side) for y in range(6, 9)] + [(9, x) for x in range(4 + P_side, 4, -1)] + [(y, 4) for y in range(8, 5, -1)]
    for p in loop:
        g[p] = C
    for x in range(6 + P_side, 58):
        g[7, x] = C                                            # output wire leaving the loop's right side
    g = fire(g, *loop[2], (0, -1))
    hits = []
    for t in range(200):
        g = step(g)
        if g[7, 55] == HD:
            hits.append(t)
    return len(loop), np.diff(hits)
per = {s: clock(s) for s in (4, 8, 12)}
check(3, "a loop of P cells emits a pulse every P ticks", all(len(d) > 3 and np.all(d == L) for L, d in per.values()),
      ", ".join(f"loop {L}: gaps {sorted(set(d.tolist()))}" for L, d in per.values()))

# [4] two electrons meeting head-on annihilate
g = np.zeros((5, 30), int); g[2, 1:29] = C
g = fire(g, 2, 3, (0, -1)); g = fire(g, 2, 26, (0, 1))
for t in range(30):
    g = step(g)
check(4, "two electrons meeting head-on cancel out", (g == HD).sum() == 0, f"heads left after 30 ticks: {(g == HD).sum()}")

# [5] fan-out: a T splits one electron into both branches
g = np.zeros((20, 40), int); g[10, 2:20] = C; g[3:18, 20] = C
g = fire(g, 10, 4, (0, -1))
seen = set()
for t in range(30):
    g = step(g)
    if g[3, 20] == HD: seen.add("up")
    if g[17, 20] == HD: seen.add("down")
check(5, "a T junction copies a signal into both branches", seen == {"up", "down"}, f"arrived at {sorted(seen)}")

# [6] a Y junction acts as OR on single pulses
def yjunc(a, b):
    g = np.zeros((15, 40), int)
    g[3, 2:14] = C; g[11, 2:14] = C
    for i in range(1, 4):
        g[3 + i, 13 + i] = C; g[11 - i, 13 + i] = C
    g[7, 17:38] = C
    if a: g = fire(g, 3, 4, (0, -1))
    if b: g = fire(g, 11, 4, (0, -1))
    out = 0
    for t in range(40):
        g = step(g)
        out += int(g[7, 35] == HD)
    return out
tt = {(a, b): yjunc(a, b) for a in (0, 1) for b in (0, 1)}
check(6, "the Y junction outputs one pulse if either or both inputs fire (OR)", tt == {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1}, f"truth table {tt}")

# [7] search: which fillings of a 3 x 3 window in a wire pass electrons one way only?
def window_test(bits):
    g = np.zeros((7, 21), int); g[3, :] = C
    g[2:5, 9:12] = np.where(np.array(bits).reshape(3, 3), C, E)
    out = []
    for start, end, back in ((1, 19, (0, -1)), (19, 1, (0, 1))):
        gg = fire(g, 3, start, back)
        hits = 0
        for t in range(80):
            gg = step(gg)
            hits += int(gg[3, end] == HD)
        out.append((hits, int((gg == HD).sum())))            # pulses out, heads still alive at the end
    return out
diodes = []
for bits in itertools.product([0, 1], repeat=9):
    if not (bits[3] or bits[4] or bits[5]):
        continue
    r = window_test(bits)
    clean = r[0][1] == 0 and r[1][1] == 0                        # nothing left running inside the window
    if clean and sorted([r[0][0], r[1][0]]) == [0, 1]:
        diodes.append((sum(bits), bits, [r[0][0] == 1, r[1][0] == 1]))
diodes.sort()
check(7, "a search over all 512 window fillings finds clean shapes that pass exactly one pulse one way and none back", len(diodes) > 0, f"{len(diodes)} one-way windows; smallest uses {diodes[0][0]} conductor cells")

# [8] a found diode passes a whole pulse train forward and nothing backward
best = next(d for d in diodes if d[2] == [True, False])
def train(bits, forward):
    g = np.zeros((7, 41), int); g[3, :] = C
    g[2:5, 19:22] = np.where(np.array(bits).reshape(3, 3), C, E)
    cnt = 0
    for t in range(120):
        if t % 6 == 0 and t < 60:
            if forward: g[3, 1] = HD; g[3, 0] = TL
            else: g[3, 39] = HD; g[3, 40] = TL
        g = step(g)
        cnt += int(g[3, 36 if forward else 4] == HD)
    return cnt
fw, bw = train(best[1], True), train(best[1], False)
check(8, "a diode from the search passes a 10-pulse train forward and blocks it backward", fw == 10 and bw == 0, f"forward {fw} pulses out, backward {bw}")

# ---------- render ----------
COL = np.array([[0.05, 0.05, 0.08], [0.25, 0.6, 1.0], [1.0, 0.3, 0.2], [0.95, 0.8, 0.2]])
def board():
    g = np.zeros((40, 72), int)
    loop = [(4, x) for x in range(4, 12)] + [(y, 12) for y in range(5, 8)] + [(8, x) for x in range(12, 3, -1)] + [(y, 3) for y in range(7, 4, -1)]
    for p in loop: g[p] = C
    g[6, 13:40] = C; g[6:30, 40] = C; g[30, 40:70] = C; g[6, 40:70] = C
    g[29:32, 54:57] = np.where(np.array(best[1]).reshape(3, 3), C, E); g[30, 54:57] = g[30, 54:57]
    for i in range(1, 6):
        g[14 + i, 40 - i] = C
    g[20, 10:35] = C
    g = fire(g, *loop[2], (0, -1))
    return g
B = board()
fig = plt.figure(figsize=(16, 9), facecolor="#0b0c10")
for k, t in enumerate((0, 30, 62, 86)):
    G = B.copy()
    for _ in range(t):
        G = step(G)
    ax = fig.add_axes([0.02 + (k % 2) * 0.33, 0.52 - (k // 2) * 0.46, 0.31, 0.42])
    ax.imshow(COL[G], interpolation="nearest"); ax.set_axis_off(); ax.set_title(f"tick {t}", color="#ddd", fontsize=10)
for k, (s, bits, r) in enumerate(diodes[:12]):
    ax = fig.add_axes([0.69 + (k % 4) * 0.075, 0.7 - (k // 4) * 0.2, 0.065, 0.16])
    g = np.zeros((5, 9), int); g[2, :] = C; g[1:4, 3:6] = np.where(np.array(bits).reshape(3, 3), C, E)
    ax.imshow(COL[g], interpolation="nearest"); ax.set_axis_off(); ax.set_title("right only" if r == [True, False] else "left only", color="#ddd", fontsize=7)
fig.text(0.69, 0.92, f"one-way windows found by search ({len(diodes)} of 512)", color="#ddd", fontsize=10)
ax = fig.add_axes([0.7, 0.07, 0.27, 0.24], facecolor="#15171d")
for L, d in per.values():
    ax.plot(np.cumsum(np.r_[0, d]), np.arange(len(d) + 1), "o-", ms=3, label=f"loop {L}")
ax.set_xlabel("tick", color="#ccc"); ax.set_ylabel("pulses out", color="#ccc"); ax.tick_params(colors="#ccc"); ax.legend(fontsize=8)
ax.set_title("loop clocks", color="#ddd", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
