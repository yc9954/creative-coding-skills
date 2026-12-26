"""Knight's tours as line art: Warnsdorff's rule, closed (re-entrant) tours, and Schwenk's theorem checked by search.

From the Wikipedia article: a knight's tour visits every square once; it is closed (re-entrant) when the last
square is a knight's move from the first. Warnsdorff's rule moves to the square with the fewest onward moves;
ties can be broken several ways. Schwenk: an m x n board (m <= n) has a closed tour unless m and n are both odd,
m is 1, 2 or 4, or m = 3 and n is 4, 6 or 8. The article's table gives 1728 directed tours on 5 x 5 and none on
2 x 2 to 4 x 4.

Our version (own code): Warnsdorff with a fixed move order and with a look-ahead tie-break, a backtracking
counter for small boards, and a backtracking search for closed tours ordered by Warnsdorff degree.

Run: python3 knight_tour.py --out knight_tour.png      (numpy + matplotlib, under a minute)
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="knight_tour.png")
args = ap.parse_args()
sys.setrecursionlimit(10000)

MOVES = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]

def graph(m, n):
    nb = []
    for r in range(m):
        for c in range(n):
            nb.append([(r + dr) * n + c + dc for dr, dc in MOVES if 0 <= r + dr < m and 0 <= c + dc < n])
    return nb

def is_tour(path, m, n, closed=False):
    nb = graph(m, n)
    ok = sorted(path) == list(range(m * n)) and all(b in nb[a] for a, b in zip(path, path[1:]))
    return ok and (not closed or path[0] in nb[path[-1]])

def warnsdorff(m, n, start, lookahead=False):
    nb = graph(m, n); seen = {start}; path = [start]
    deg = lambda s: sum(t not in seen for t in nb[s])
    while len(path) < m * n:
        cand = [t for t in nb[path[-1]] if t not in seen]
        if not cand:
            return path
        if lookahead:
            key = lambda t: (deg(t), min([deg(u) for u in nb[t] if u not in seen and u != t] or [9]))
        else:
            key = deg
        nxt = min(cand, key=key)
        seen.add(nxt); path.append(nxt)
    return path

def count_tours(m, n):
    nb = graph(m, n); N = m * n; full = (1 << N) - 1
    def go(s, mask):
        if mask == full:
            return 1
        return sum(go(t, mask | (1 << t)) for t in nb[s] if not mask >> t & 1)
    return sum(go(s, 1 << s) for s in range(N))

def closed_tour(m, n, limit=3_000_000):
    """Backtracking from square 0, ordered by Warnsdorff degree. Returns (path, exhausted)."""
    nb = graph(m, n); N = m * n
    seen = [False] * N; seen[0] = True; path = [0]; calls = [0]
    def go():
        calls[0] += 1
        if calls[0] > limit:
            raise TimeoutError
        s = path[-1]
        if len(path) == N:
            return 0 in nb[s]
        if not any(not seen[u] for u in nb[0]):
            return False                                   # no way back to the start any more
        cand = [t for t in nb[s] if not seen[t]]
        cand.sort(key=lambda t: sum(not seen[u] for u in nb[t]))
        if len(path) < N - 1:                              # an unvisited square with no free neighbour is a dead end
            free = [u for u in range(N) if not seen[u] and u not in nb[s]]
            if any(all(seen[v] for v in nb[u]) for u in free):
                return False
        for t in cand:
            seen[t] = True; path.append(t)
            if go():
                return True
            seen[t] = False; path.pop()
        return False
    try:
        return (list(path) if go() else None), True
    except TimeoutError:
        return None, False

def schwenk(m, n):
    m, n = min(m, n), max(m, n)
    return not (m % 2 and n % 2) and m not in (1, 2, 4) and not (m == 3 and n in (4, 6, 8))

# [1, 2] Warnsdorff on 8 x 8 from all 64 squares, plain and with a look-ahead tie-break
plain = sum(len(warnsdorff(8, 8, s)) == 64 for s in range(64))
look = [warnsdorff(8, 8, s, True) for s in range(64)]
look_ok = sum(len(p) == 64 and is_tour(p, 8, 8) for p in look)
check(1, "Warnsdorff with a plain tie-break gets stuck from some squares", plain < 64,
      f"{plain}/64 starts finish with ties broken by move order")
check(2, "a look-ahead tie-break finishes from every square", look_ok == 64,
      f"{look_ok}/64 starts give a valid tour when ties go to the square whose best neighbour has fewest moves")

# [3] counts by brute force on small boards match the article's table
counts = {k: count_tours(k, k) for k in (1, 2, 3, 4, 5)}
check(3, "directed tours on 1x1..5x5 are 1, 0, 0, 0, 1728", [counts[k] for k in (1, 2, 3, 4, 5)] == [1, 0, 0, 0, 1728],
      f"backtracking count: {counts}")

# [4] colour parity: every move changes colour, so odd boards have no closed tour
p = look[0]
cols = [(s // 8 + s % 8) % 2 for s in p]
check(4, "every knight move changes square colour", all(a != b for a, b in zip(cols, cols[1:])),
      "so a closed tour needs as many light as dark squares, impossible when m*n is odd")

# [5] Schwenk's theorem on every board 3 <= m <= n with m*n <= 30, exhaustively, and a few bigger ones found
small = [(m, n) for m in range(3, 7) for n in range(m, 11) if m * n <= 30]
agree, exhaustive, unfinished = [], True, []
for m, n in small:
    path, done = closed_tour(m, n)
    found = path is not None and is_tour(path, m, n, True)
    exhaustive &= done or found
    if not (done or found):
        unfinished.append(f"{m}x{n}")
    agree.append(found == schwenk(m, n))
check(5, "closed tours exist exactly where Schwenk says (all boards with m*n <= 30)", all(agree) and exhaustive,
      f"{sum(agree)}/{len(small)} boards agree, unfinished searches {unfinished}; closed tours on "
      f"{[f'{m}x{n}' for (m, n), a in zip(small, agree) if schwenk(m, n)]}")
big = {}
for m, n in ((3, 10), (6, 6), (8, 8), (5, 6), (3, 12)):
    path, _ = closed_tour(m, n)
    big[(m, n)] = path
check(6, "closed tours found on 3x10, 5x6, 6x6, 8x8, 3x12", all(v is not None and is_tour(v, m, n, True) for (m, n), v in big.items()),
      f"found: {[f'{m}x{n}' for (m, n), v in big.items() if v is not None]}; each visits every square once and closes")

# [7] 3 x 8 has an open tour but no closed one
c38, done38 = closed_tour(3, 8)
open38 = c38 is None and done38
w38 = None
for s in range(24):
    q = warnsdorff(3, 8, s, True)
    if len(q) == 24:
        w38 = q; break
check(7, "3x8: open tours exist, closed ones do not", open38 and w38 is not None and is_tour(w38, 3, 8),
      f"exhaustive closed search on 3x8 finds none; Warnsdorff open tour from square {w38[0] if w38 else None}")

# [8] the closed 8 x 8 tour turned 180 degrees is still a closed tour (board symmetry)
t8 = big[(8, 8)]
rot = [63 - s for s in t8]
check(8, "turning a closed tour 180 degrees gives another closed tour", is_tour(rot, 8, 8, True) and rot != t8,
      "symmetry maps knight moves to knight moves")

# render
def xy(path, n):
    return np.array([(s % n, s // n) for s in path], float)
fig = plt.figure(figsize=(16, 9), facecolor="#101014")
panels = [((8, 8), big[(8, 8)], True, "8 x 8 closed tour"), ((6, 6), big[(6, 6)], True, "6 x 6 closed tour"),
          ((5, 5), warnsdorff(5, 5, 0, True), False, "5 x 5 open tour (no closed one exists)"),
          ((3, 10), big[(3, 10)], True, "3 x 10 closed tour"), ((12, 12), warnsdorff(12, 12, 0, True), False, "12 x 12 Warnsdorff, open")]
boxes = [[0.02, 0.36, 0.33, 0.6], [0.37, 0.48, 0.25, 0.48], [0.66, 0.5, 0.2, 0.44], [0.37, 0.06, 0.5, 0.28], [0.02, 0.02, 0.3, 0.32]]
for (box, ((m, n), path, closed, title)) in zip(boxes, panels):
    a = fig.add_axes(box); a.set_facecolor("#101014")
    P = xy(path + ([path[0]] if closed else []), n)
    segs = np.stack([P[:-1], P[1:]], 1)
    lc = LineCollection(segs, cmap="turbo", linewidths=1.6)
    lc.set_array(np.linspace(0, 1, len(segs))); a.add_collection(lc)
    a.scatter(P[:, 0], P[:, 1], s=6, color="#ddd", zorder=3)
    a.set_xlim(-0.6, n - 0.4); a.set_ylim(-0.6, m - 0.4); a.set_aspect("equal"); a.axis("off")
    a.set_title(title, color="#ddd", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
