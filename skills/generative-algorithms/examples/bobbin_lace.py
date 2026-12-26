"""Bobbin lace as a braid: every stitch is a word in two moves, cross (C) and twist (T), on two pairs of bobbins.

Sources read: Jo Edkins' lace pages: half stitch is "swap the middle two bobbins (left over right), then both the outer
pairs (right over left)", which is half of a cloth stitch and twist; torchon ground is half stitch, pin, half stitch,
its threads run in straight diagonal lines and its pairs stay together, while in solid half stitch the pairs get mixed
up. Wikipedia (Bobbin lace, Bobbin lace ground): bobbins are used in pairs; grounds sit on a 45 degree grid.

Our model (own code): threads sit in slots. C swaps slots 2 and 3 of a four-bobbin stitch (the left one goes over);
T swaps slots 1-2 and 3-4 (the right one of each pair goes over). Cloth stitch is CTC (our convention, a common one;
the pages we read do not spell it out). A piece is a list of stitches over time; we track every thread and every
crossing, and draw each thread as a coloured line.

Run: python3 bobbin_lace.py --out bobbin_lace.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="bobbin_lace.png")
args = ap.parse_args()

class Pillow:
    """Threads in slots; apply stitches to pairs (p, p+1) = slots 2p..2p+3; record moves and crossings."""
    def __init__(self, n_pairs):
        self.slots = list(range(2 * n_pairs))                 # slots[s] = thread id
        self.t = 0
        self.hist = [list(self.slots)]                         # slot contents after every move
        self.cross = []                                        # (time, thread on top, thread underneath)
    def _swap(self, s, top_moves_right):
        a, b = self.slots[s], self.slots[s + 1]
        top, under = (a, b) if top_moves_right else (b, a)
        self.cross.append((self.t, top, under))
        self.slots[s], self.slots[s + 1] = b, a
    def move(self, p, m):
        s = 2 * p
        if m == "C":
            self._swap(s + 1, True)                            # left over right
        else:
            self._swap(s, False); self._swap(s + 2, False)     # right over left in each pair
        self.t += 1
        self.hist.append(list(self.slots))
    def twist_pair(self, q):
        self._swap(2 * q, False); self.t += 1; self.hist.append(list(self.slots))
    def stitch(self, p, word):
        for m in word:
            self.move(p, m)
    def path(self, th):
        return np.array([h.index(th) for h in self.hist])

def perm(word):
    P = Pillow(2); P.stitch(0, word)
    return "".join("abcd"[i] for i in P.slots)

# [1] the moves as permutations of bobbins a b c d
w = {k: perm(k) for k in ("C", "T", "CT", "CTC", "CTCT")}
check(1, "cross, twist and the stitches built from them", w == {"C": "acbd", "T": "badc", "CT": "cadb", "CTC": "cdab", "CTCT": "dcba"},
      ", ".join(f"{k} -> {v}" for k, v in w.items()) + " (cloth stitch CTC swaps whole pairs; CTCT also reverses each pair)")

# swatches
NP = 8
def cloth(word, rows):
    """Worker pair starts on the left and works across the passives with `word`, back and forth."""
    P = Pillow(NP)
    for r in range(rows):
        rng = range(NP - 1) if r % 2 == 0 else range(NP - 2, -1, -1)
        for p in rng:
            P.stitch(p, word)
        if r < rows - 1:
            P.twist_pair(NP - 1 if r % 2 == 0 else 0)         # twist the worker at the edge before it turns
    return P
def ground(word, rows):
    """45 degree ground: stitches on pairs (0,1),(2,3).. then (1,2),(3,4).. alternately."""
    P = Pillow(NP); marks = [0]
    for r in range(rows):
        for p in range(r % 2, NP - 1, 2):
            P.stitch(p, word)
        marks.append(P.t)
    return P, marks

C8 = cloth("CTC", 8)
H8 = cloth("CT", 8)

# [2] cloth stitch: passives hang straight down, the worker pair crosses the full width every row
pas = [C8.path(th) for th in range(2, 2 * NP)]
wrk = [C8.path(th) for th in (0, 1)]
prange = max(np.ptp(p) for p in pas)
check(2, "in cloth stitch the passive threads stay within one pair width while the worker pair travels across", prange <= 3 and all(np.ptp(p) == 2 * NP - 1 or np.ptp(p) >= 2 * NP - 2 for p in wrk),
      f"largest passive range {prange} slots; worker threads range {[int(np.ptp(p)) for p in wrk]} of {2 * NP - 1}")

# [3] cloth stitch is woven: along one row the worker threads alternate over and under the passive threads they cross
def alternation(P, workers, t0, t1):
    rates = []
    for wth in workers:
        seq = [top == wth for t, top, under in P.cross if t0 <= t < t1 and wth in (top, under) and (top not in workers or under not in workers)]
        if len(seq) > 2:
            rates.append(np.mean([seq[i] != seq[i + 1] for i in range(len(seq) - 1)]))
    return rates
first_row_end = 3 * (NP - 1)
rates = alternation(C8, (0, 1), 0, first_row_end)
check(3, "the worker threads go alternately over and under the passives, like plain weave", len(rates) == 2 and min(rates) == 1.0,
      f"alternation rate of each worker thread on the first row: {[round(float(r), 2) for r in rates]}")

# [4] half stitch: the pairs mix; one thread travels across each row and the others drift diagonally
travellers = [th for th in range(2 * NP) if np.ptp(H8.path(th)) >= 2 * NP - 2]
ranges_h = sorted(int(np.ptp(H8.path(th))) for th in range(2 * NP))
pairs_kept = np.mean([abs(H8.slots.index(2 * q) - H8.slots.index(2 * q + 1)) == 1 and min(H8.slots.index(2 * q), H8.slots.index(2 * q + 1)) % 2 == 0 for q in range(NP)])
check(4, "in solid half stitch the pairs get mixed up and threads drift further than cloth-stitch passives", pairs_kept < 0.5 and np.median(ranges_h) > prange,
      f"threads that crossed the full width: {len(travellers)}; median thread range {np.median(ranges_h):.0f} vs {prange} in cloth stitch; pairs still together {pairs_kept:.0%}")

# [5, 6] torchon ground (half stitch, pin, half stitch = CT CT): pairs stay together and threads run straight diagonally
G, gm = ground("CTCT", 12)
together = all(all(sorted(h[2 * q: 2 * q + 2]) in ([2 * k, 2 * k + 1] for k in range(NP)) for q in range(NP)) for h in [G.hist[t] for t in gm])
check(5, "in torchon ground every pair stays together after every stitch", together, f"checked {len(gm)} rows x {NP} pairs")
def straight(P, marks, th):
    x = np.array([P.hist[t].index(th) // 2 for t in marks])
    d = np.diff(x)
    moving = d[d != 0]
    turns = int(np.sum(moving[1:] != moving[:-1]))
    edge_turns = int(np.sum((moving[1:] != moving[:-1]) & np.isin(x[1:][d != 0][:-1], [0, NP - 1])))
    return turns, edge_turns
st = [straight(G, gm, th) for th in range(2 * NP)]
check(6, "torchon threads run in straight diagonals and only turn at the edges", all(t == e for t, e in st) and sum(t for t, _ in st) > 0,
      f"turns per thread {[t for t, _ in st]}, all at the edge pairs")

# [7] the same ground with half stitch only (CT, no second half stitch) does not keep pairs together
G2, gm2 = ground("CT", 12)
kept2 = np.mean([sorted(G2.hist[gm2[-1]][2 * q: 2 * q + 2]) in ([2 * k, 2 * k + 1] for k in range(NP)) for q in range(NP)])
check(7, "a ground of single half stitches loses the pairs", kept2 < 0.5, f"pairs still together after 12 rows: {kept2:.0%} (torchon CTCT keeps 100%)")

# [8] lace is a braid: undoing every move in reverse order (the same swap, passed back the other way) restores the start
B = ground("CTCT", 12)[0]
moves = []
P = Pillow(NP)
for r in range(12):
    for p in range(r % 2, NP - 1, 2):
        for m in "CTCT":
            moves.append((p, m)); P.move(p, m)
for p, m in reversed(moves):
    P.move(p, m)
check(8, "every stitch can be undone: reversing the moves restores the thread order", P.slots == list(range(2 * NP)) and B.slots != list(range(2 * NP)),
      f"after {len(moves)} moves and their reverse the order is {'restored' if P.slots == list(range(2 * NP)) else 'wrong'}")

# render: each swatch is a braid diagram, time going down, threads coloured
fig = plt.figure(figsize=(16, 9), facecolor="#1d2430")
cols = plt.cm.tab20(np.linspace(0, 1, 2 * NP))
def draw(ax, P, title, wcol=None, every=1):
    hist = np.array(P.hist)                                    # time x slot -> thread
    T = len(hist)
    pos = np.zeros((2 * NP, T))
    for t in range(T):
        pos[hist[t], t] = np.arange(2 * NP)
    y = np.arange(T)
    over = {}
    for t, top, under in P.cross:
        over[(t, top)] = True
    for th in range(2 * NP):
        c = cols[th] if wcol is None else ("#ff5a4f" if th in wcol else "#e8e2d4")
        ax.plot(pos[th], -y, color="#1d2430", lw=4.6, solid_capstyle="round")
        ax.plot(pos[th], -y, color=c, lw=2.2, solid_capstyle="round")
    for t, top, under in P.cross:                              # redraw the top thread of each crossing over the other
        c = cols[top] if wcol is None else ("#ff5a4f" if top in wcol else "#e8e2d4")
        ax.plot(pos[top, t:t + 2], [-t, -t - 1], color="#1d2430", lw=4.6)
        ax.plot(pos[top, t:t + 2], [-t, -t - 1], color=c, lw=2.2)
    ax.set_xlim(-1, 2 * NP); ax.set_axis_off()
    ax.set_title(title, color="#e8e2d4", fontsize=10)
draw(fig.add_axes([0.02, 0.05, 0.22, 0.88]), C8, "cloth stitch CTC: worker pair (red) across straight passives", wcol=(0, 1))
draw(fig.add_axes([0.27, 0.05, 0.22, 0.88]), H8, "half stitch CT: threads drift, pairs mix")
draw(fig.add_axes([0.52, 0.05, 0.22, 0.88]), G, "torchon ground CT pin CT: straight diagonals")
draw(fig.add_axes([0.77, 0.05, 0.22, 0.88]), G2, "ground of single CT: pairs lost")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
