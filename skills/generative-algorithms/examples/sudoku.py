"""Sudoku generation: random full grids, proper (unique) puzzles, minimal and symmetric clue sets, and grading.

A sudoku grid of box size b has N = b*b rows, columns and boxes, each holding 1..N once. A puzzle is
"proper" when its clues have exactly one completion, and "minimal" when no clue can be removed without
letting in a second completion (both words as Wikipedia's Mathematics of Sudoku uses them).

Everything here is our own code:
- solver: depth-first search over bitmasks, always branching on the empty cell with the fewest candidates,
  that stops once it has found `limit` solutions (limit 2 is all a uniqueness test needs);
- full grid: the same search on an empty grid with the candidate order shuffled;
- minimal puzzle: visit the 81 cells in random order and drop each clue if the puzzle stays proper. One pass
  is enough: a clue that could not go stays needed, because dropping more clues only adds solutions;
- symmetric puzzle: drop clues in 180 degree pairs (cell i with cell 80 - i) under the same test;
- grading: how far the two hand techniques "naked single" (a cell with one candidate left) and "hidden
  single" (a digit with one place left in a row, column or box) get. Puzzles they finish need no guessing.

Run: python3 sudoku.py --out sudoku.png      (numpy + matplotlib, about 10 s)
"""
import argparse, random, sys, time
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
ap.add_argument("--out", default="sudoku.png")
ap.add_argument("--puzzles", type=int, default=200)
args = ap.parse_args()


class Board:
    """Geometry of a box-size-b sudoku: cell -> row, column, box, and the 3N houses."""
    def __init__(self, b):
        self.b, self.N = b, b * b
        N = self.N
        self.cells = N * N
        self.row = [i // N for i in range(self.cells)]
        self.col = [i % N for i in range(self.cells)]
        self.box = [(i // N // b) * b + (i % N) // b for i in range(self.cells)]
        self.houses = ([[r * N + c for c in range(N)] for r in range(N)] +
                       [[r * N + c for r in range(N)] for c in range(N)] +
                       [[i for i in range(self.cells) if self.box[i] == k] for k in range(N)])
        self.full = (1 << N) - 1

    def solve(self, grid, limit=2, rng=None):
        """Return (number of solutions found, capped at limit; first solution or None)."""
        N, row, col, box = self.N, self.row, self.col, self.box
        g = list(grid)
        R, C, B = [0] * N, [0] * N, [0] * N
        for i, v in enumerate(g):
            if v:
                m = 1 << (v - 1)
                if R[row[i]] & m or C[col[i]] & m or B[box[i]] & m:
                    return 0, None
                R[row[i]] |= m; C[col[i]] |= m; B[box[i]] |= m
        empty = [i for i in range(self.cells) if not g[i]]
        found = [0, None]
        full = self.full

        def rec(empty):
            if not empty:
                found[0] += 1
                if found[1] is None:
                    found[1] = list(g)
                return found[0] >= limit
            best, bestm, bc = -1, 0, 99
            for k, i in enumerate(empty):
                m = full & ~(R[row[i]] | C[col[i]] | B[box[i]])
                c = bin(m).count("1")
                if c < bc:
                    best, bestm, bc = k, m, c
                    if c <= 1:
                        break
            if bc == 0:
                return False
            i = empty[best]
            rest = empty[:best] + empty[best + 1:]
            digits = [d for d in range(N) if bestm >> d & 1]
            if rng is not None:
                rng.shuffle(digits)
            r, c, bx = row[i], col[i], box[i]
            for d in digits:
                m = 1 << d
                R[r] |= m; C[c] |= m; B[bx] |= m; g[i] = d + 1
                stop = rec(rest)
                R[r] ^= m; C[c] ^= m; B[bx] ^= m; g[i] = 0
                if stop:
                    return True
            return False

        rec(empty)
        return found[0], found[1]

    def valid_full(self, g):
        want = set(range(1, self.N + 1))
        return all(set(g[i] for i in h) == want for h in self.houses)

    def grade(self, grid):
        """Apply naked singles, then hidden singles, until stuck. Return (level, cells left, grid so far).
        level 1: naked singles alone finish it; 2: hidden singles needed too; 3: stuck (needs more)."""
        N = self.N
        g = list(grid)
        used_hidden = False
        while True:
            cand = [0] * self.cells
            for i in range(self.cells):
                if not g[i]:
                    cand[i] = self.full
            for h in self.houses:
                seen = 0
                for i in h:
                    if g[i]:
                        seen |= 1 << (g[i] - 1)
                for i in h:
                    if not g[i]:
                        cand[i] &= ~seen
            progress = False
            for i in range(self.cells):
                if not g[i] and bin(cand[i]).count("1") == 1:
                    g[i] = cand[i].bit_length()
                    progress = True
            if progress:
                continue
            for h in self.houses:
                for d in range(N):
                    spots = [i for i in h if not g[i] and cand[i] >> d & 1]
                    if len(spots) == 1 and not any(g[i] == d + 1 for i in h):
                        g[spots[0]] = d + 1
                        progress = used_hidden = True
                if progress:
                    break
            if not progress:
                left = sum(1 for v in g if not v)
                if left == 0:
                    return (2 if used_hidden else 1), 0, g
                return 3, left, g


def full_grid(bd, rng):
    return bd.solve([0] * bd.cells, limit=1, rng=rng)[1]


def minimal_puzzle(bd, sol, rng):
    p = list(sol)
    order = list(range(bd.cells))
    rng.shuffle(order)
    for i in order:
        v, p[i] = p[i], 0
        if bd.solve(p, 2)[0] != 1:
            p[i] = v
    return p


def symmetric_puzzle(bd, sol, rng):
    p = list(sol)
    pairs = [i for i in range(bd.cells) if i <= bd.cells - 1 - i]
    rng.shuffle(pairs)
    for i in pairs:
        j = bd.cells - 1 - i
        vi, vj = p[i], p[j]
        p[i] = p[j] = 0
        if bd.solve(p, 2)[0] != 1:
            p[i], p[j] = vi, vj
    return p


def transform(bd, g, rng):
    """A random element of the validity-preserving group: band, stack, row-in-band and column-in-stack
    permutations, optional transpose, and a relabelling of the digits."""
    b, N = bd.b, bd.N
    def perm_lines():
        bands = list(range(b)); rng.shuffle(bands)
        out = []
        for band in bands:
            inner = list(range(b)); rng.shuffle(inner)
            out += [band * b + k for k in inner]
        return out
    rows, cols = perm_lines(), perm_lines()
    tr = rng.random() < 0.5
    lab = list(range(1, N + 1)); rng.shuffle(lab)
    out = [0] * bd.cells
    for r in range(N):
        for c in range(N):
            v = g[rows[r] * N + cols[c]]
            rr, cc = (c, r) if tr else (r, c)
            out[rr * N + cc] = lab[v - 1] if v else 0
    return out


rng = random.Random(7)

# [1] all 4 x 4 grids
b2 = Board(2)
n4 = b2.solve([0] * 16, limit=10 ** 6)[0]
check(1, "every 4 x 4 grid counted", n4 == 288,
      f"{n4} complete 4 x 4 grids by exhaustive search (OEIS A107739 lists 288)")

bd = Board(3)

# [2] random full grids
grids = [full_grid(bd, rng) for _ in range(20)]
ok2 = all(bd.valid_full(g) for g in grids) and len({tuple(g) for g in grids}) == 20
check(2, "random full grids are valid and different", ok2,
      f"20 shuffled-search grids, all rows, columns and boxes hold 1..9, {len({tuple(g) for g in grids})} distinct")

# minimal puzzles
t = time.time()
mins, sols = [], []
for k in range(args.puzzles):
    s = full_grid(bd, rng)
    sols.append(s)
    mins.append(minimal_puzzle(bd, s, rng))
t_min = (time.time() - t) / args.puzzles

# [3] the group
order = 2 * 6 ** 8
ok3 = True
for k in range(10):
    s, p = sols[k], mins[k]
    rs = random.Random(100 + k)
    ts = transform(bd, s, rs)
    tp = transform(bd, p, random.Random(100 + k))
    cnt, tsol = bd.solve(tp, 2)
    ok3 &= bd.valid_full(ts) and cnt == 1 and tsol == ts
check(3, "symmetries keep grids valid and puzzles proper", ok3 and order == 3359232,
      f"10 random symmetries (one of {order:,} rearrangements times 9! relabellings): transformed grids valid, "
      f"transformed puzzles still have one solution, which is the transformed grid")

# [4] proper and minimal
ok4, removals = True, 0
for p, s in zip(mins, sols):
    cnt, sol = bd.solve(p, 2)
    ok4 &= cnt == 1 and sol == s
    for i in range(bd.cells):
        if p[i]:
            q = list(p); q[i] = 0
            ok4 &= bd.solve(q, 2)[0] == 2
            removals += 1
check(4, "puzzles are proper and minimal", ok4,
      f"{len(mins)} puzzles each have exactly one solution, and all {removals} single-clue removals let in a second")

# [5] clue counts
clues = np.array([sum(1 for v in p if v) for p in mins])
check(5, "clue counts sit inside the known bounds", clues.min() >= 17 and clues.max() <= 40,
      f"minimal puzzles have {clues.min()} to {clues.max()} clues, mean {clues.mean():.1f} "
      f"(17 is proven least for any proper puzzle, 40 the largest minimal puzzle known); "
      f"{t_min:.2f} s per puzzle")

# [6] symmetric puzzles
syms = [symmetric_puzzle(bd, s, rng) for s in sols[:10]]
ok6 = all(bd.solve(p, 2)[0] == 1 and all(bool(p[i]) == bool(p[80 - i]) for i in range(81)) for p in syms)
sc = [sum(1 for v in p if v) for p in syms]
check(6, "180 degree symmetric puzzles", ok6 and min(sc) >= 18,
      f"10 puzzles with clue patterns unchanged by a half turn, each proper, {min(sc)} to {max(sc)} clues "
      f"(18 is believed least with this symmetry)")

# [7] grading
grades = [bd.grade(p) for p in mins]
lv = np.array([g[0] for g in grades])
ok7 = all(g[2] == s for g, s in zip(grades, sols) if g[0] < 3)
ok7 &= all(all(a == 0 or a == bs for a, bs in zip(g[2], s)) for g, s in zip(grades, sols))
share = [float((lv == k).mean()) for k in (1, 2, 3)]
check(7, "hand techniques never place a wrong digit", ok7,
      f"naked singles alone finish {share[0]:.0%}, with hidden singles {share[0] + share[1]:.0%}, "
      f"{share[2]:.0%} stall (mean {np.mean([g[1] for g in grades if g[0] == 3] or [0]):.0f} cells left); "
      f"every digit they place matches the unique solution")

# [8] grade is a symmetry invariant
ok8 = all(bd.grade(transform(bd, p, random.Random(200 + k)))[0] == lv[k] for k, p in enumerate(mins[:20]))
check(8, "difficulty does not change under symmetries", ok8,
      "20 puzzles keep their grade after a random rearrangement and relabelling")

# render
easy = next(k for k in range(len(mins)) if lv[k] < 3)
hard = next(k for k in range(len(mins)) if lv[k] == 3) if (lv == 3).any() else 0
fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")

def draw(ax, p, s, title, stuck=None):
    ax.set_xlim(0, 9); ax.set_ylim(9, 0); ax.set_aspect("equal"); ax.axis("off")
    for k in range(10):
        lw = 2.4 if k % 3 == 0 else 0.6
        ax.plot([k, k], [0, 9], color="#222", lw=lw)
        ax.plot([0, 9], [k, k], color="#222", lw=lw)
    for i in range(81):
        r, c = divmod(i, 9)
        if p[i]:
            ax.add_patch(plt.Rectangle((c, r), 1, 1, color="#e6dfcf", zorder=0))
            ax.text(c + .5, r + .54, str(p[i]), ha="center", va="center", fontsize=15, weight="bold", color="#1a1a1a")
        else:
            col = "#b33" if stuck is not None and not stuck[i] else "#8a8a8a"
            ax.text(c + .5, r + .54, str(s[i]), ha="center", va="center", fontsize=12, color=col)
    ax.set_title(title, fontsize=12)

ax = fig.add_axes([0.02, 0.32, 0.3, 0.6])
draw(ax, mins[easy], sols[easy], f"minimal, {clues[easy]} clues: singles finish it ({'naked' if lv[easy] == 1 else 'naked + hidden'})")
ax = fig.add_axes([0.35, 0.32, 0.3, 0.6])
g3 = grades[hard][2]
draw(ax, mins[hard], sols[hard], f"minimal, {clues[hard]} clues: singles stall ({grades[hard][1]} left, red)", stuck=g3)
ax = fig.add_axes([0.68, 0.32, 0.3, 0.6])
draw(ax, syms[0], sols[0], f"half-turn symmetric, {sc[0]} clues")

ax = fig.add_axes([0.06, 0.06, 0.4, 0.2])
ax.hist(clues, bins=np.arange(clues.min() - .5, clues.max() + 1.5), color="#4a6fa5", edgecolor="white")
ax.set_xlabel("clues in a minimal puzzle"); ax.set_ylabel("puzzles")
ax.set_facecolor("#f4f1ea")
ax = fig.add_axes([0.56, 0.06, 0.4, 0.2])
ax.barh(["naked singles", "+ hidden singles", "stall"], share, color=["#6a9f58", "#d9a441", "#b34a3c"])
ax.set_xlim(0, 1); ax.set_xlabel(f"share of {len(mins)} minimal puzzles"); ax.set_facecolor("#f4f1ea")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
