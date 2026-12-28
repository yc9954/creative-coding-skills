"""Macrame: square-knot nets from cords on a dowel, cord use per cord, and Cavandoli two-colour hitching from a chart.

Source read: Wikipedia, Macrame (the main knots are the square (reef) knot and half hitches; the double half hitch
is the main knot of Cavandoli macrame; reverse half hitches keep the two halves of a balanced piece even (not modelled here); granny
knots beside square knots in 1970s jewellery; large wall hangings start on a dowel holding dozens of cords;
sailors called it square knotting; cotton, linen, hemp, jute, leather and yarn).

Our models and numbers (not the source's): a square knot as four cords where the outer two (working cords) wrap
the middle two (fillers); alternating rows shift the groups by two cords; how much cord each knot uses; which
cords end up tied together (union-find); Cavandoli as a chart read row by row with the holder carried back and
forth, a vertical double half hitch where the holder's colour shows and a horizontal one where the cord's colour
shows.
Run: python macrame.py --out macrame.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="macrame.png"); args = ap.parse_args()
FAILS = []
NCHECK = 6
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

N = 24                           # cords on the dowel
ROWS = 16
KNOT_H = 1.2                     # cm of panel per square-knot row (ours)
WORK_USE, FILL_USE = 4.0, 1.0    # cm of cord a working cord / filler uses per knot (ours)

def plan(alternate=True):
    """Square-knot groups per row: (a, b, c, d) with a, d working and b, c fillers."""
    rows = []
    for r in range(ROWS):
        off = 2 if (alternate and r % 2) else 0
        rows.append([(s, s + 1, s + 2, s + 3) for s in range(off, N - 3, 4)])
    return rows

class DSU:
    def __init__(s, n): s.p = list(range(n))
    def f(s, x):
        while s.p[x] != x: s.p[x] = s.p[s.p[x]]; x = s.p[x]
        return x
    def u(s, a, b): s.p[s.f(a)] = s.f(b)

# ---------------- 1. alternating square knots knit the cords into one net ----------------
def components(rows):
    d = DSU(N)
    for row in rows:
        for g in row:
            for c in g[1:]: d.u(g[0], c)
    return len({d.f(i) for i in range(N)})
c_alt, c_same = components(plan(True)), components(plan(False))
check(1, "alternating the square-knot groups by two cords each row ties every cord into one net; repeating the same groups leaves separate sinnets",
      c_alt == 1 and c_same == N // 4, f"{N} cords: {c_alt} piece alternating, {c_same} separate sinnets without")

# ---------------- 2. cord use: sinnets eat their working cords, alternating evens out the edges ----------------
def cord_use(rows, swap_roles=False):
    use = np.zeros(N)
    for r, row in enumerate(rows):
        for (a, b, c, d) in row:
            if swap_roles and r % 4 >= 2: a, b, c, d = b, a, d, c          # swap working and filler every two rows
            use[[a, d]] += WORK_USE; use[[b, c]] += FILL_USE
        tied = {x for g in row for x in g}
        for x in range(N):
            if x not in tied: use[x] += KNOT_H                              # an edge cord left out of the row just hangs straight
    return use
u_same = cord_use(plan(False)); u_alt = cord_use(plan(True)); u_swap = cord_use(plan(False), swap_roles=True)
rs = lambda u: u.max() / u.min()
check(2, "working cords use about four times what fillers do, so a sinnet's outer cords must be cut much longer; alternating and swapping roles even it out",
      rs(u_same) > 3 and rs(u_alt) < 0.8 * rs(u_same) and rs(u_swap) < 1.8,
      f"longest/shortest cord use over {ROWS} rows: same groups {rs(u_same):.1f}, alternating {rs(u_alt):.1f}, sinnets swapping working and filler {rs(u_swap):.1f}")

# ---------------- 4. Cavandoli: a two-colour chart worked in double half hitches ----------------
CH = ["................",
      "....##....##....",
      "...####..####...",
      "..############..",
      "..############..",
      "...##########...",
      "....########....",
      ".....######.....",
      "......####......",
      ".......##.......",
      "................"]
chart = np.array([[1 if ch == "#" else 0 for ch in row] for row in CH])
CR, CC = chart.shape
instr = []; holder_side = "left"
for r in range(CR):
    cols = range(CC) if holder_side == "left" else range(CC - 1, -1, -1)
    for c in cols: instr.append((r, c, "vertical" if chart[r, c] else "horizontal"))
    holder_side = "right" if holder_side == "left" else "left"           # the holder turns and comes back
ends_ok = all(instr[i * CC + CC - 1][1] == instr[(i + 1) * CC][1] for i in range(CR - 1))
shown = np.zeros_like(chart)
for r, c, kind in instr: shown[r, c] = 1 if kind == "vertical" else 0  # vertical hitch: the holder colour shows
check(3, "Cavandoli: every chart cell is one double half hitch, vertical where the holder's colour should show and horizontal elsewhere, with the holder turning at each row end",
      len(instr) == chart.size and np.array_equal(shown, chart) and ends_ok,
      f"{CR} x {CC} chart: {len(instr)} hitches, {int(chart.sum())} vertical; each row starts where the last ended: {ends_ok}")

# 5. the holder is used up by vertical hitches, the vertical cords by horizontal ones
HOLD_V, HOLD_H, CORD_V, CORD_H = 3.0, 0.6, 0.6, 3.0     # cm per hitch (ours)
holder = sum(HOLD_V if k == "vertical" else HOLD_H for _, _, k in instr)
per_cord = np.array([sum(CORD_V if chart[r, c] else CORD_H for r in range(CR)) for c in range(CC)])
check(4, "in Cavandoli the holder cord pays for the motif and each vertical cord pays for the background, so cords crossing the motif need less",
      per_cord[CC // 2] < per_cord[0] and holder > CR * CC * HOLD_H,
      f"holder {holder:.0f} cm; vertical cords from {per_cord.min():.1f} cm (through the heart) to {per_cord.max():.1f} cm (edge)")

# ---------------- render ----------------
SP = 22                                                  # px per cord spacing
H_IMG, W_IMG = ROWS * 2 * SP + 120, N * SP + 40
img = np.ones((H_IMG, W_IMG, 3)) * np.array([0.93, 0.91, 0.87])
cv2.line(img, (10, 30), (W_IMG - 10, 30), (0.45, 0.30, 0.18), 10, cv2.LINE_AA)       # the dowel
cord_c = np.array([0.88, 0.82, 0.70]); shade = np.array([0.60, 0.52, 0.42])
xs = 20 + np.arange(N) * SP + SP / 2
ypos = lambda r: 50 + r * 2 * SP
for row_i, row in enumerate(plan(True)):
    y0, y1 = ypos(row_i), ypos(row_i + 1)
    tied = {x for g in row for x in g}
    for (a, b, c, d) in row:
        xc = (xs[b] + xs[c]) / 2; yk = (y0 + y1) / 2
        for k, x in enumerate((a, b, c, d)):                                 # cords run in to the knot and out of it
            cv2.line(img, (int(xs[x]), int(y0)), (int(xc + (k - 1.5) * 5), int(yk - 10)), tuple(shade), 5, cv2.LINE_AA)
            cv2.line(img, (int(xs[x]), int(y0)), (int(xc + (k - 1.5) * 5), int(yk - 10)), tuple(cord_c), 3, cv2.LINE_AA)
            cv2.line(img, (int(xc + (k - 1.5) * 5), int(yk + 10)), (int(xs[x]), int(y1)), tuple(shade), 5, cv2.LINE_AA)
            cv2.line(img, (int(xc + (k - 1.5) * 5), int(yk + 10)), (int(xs[x]), int(y1)), tuple(cord_c), 3, cv2.LINE_AA)
        cv2.ellipse(img, (int(xc), int(yk)), (16, 12), 0, 0, 360, tuple(shade), -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(xc), int(yk)), (14, 10), 0, 0, 360, tuple(cord_c), -1, cv2.LINE_AA)
        cv2.line(img, (int(xc - 12), int(yk)), (int(xc + 12), int(yk)), tuple(shade), 2, cv2.LINE_AA)
    for x in range(N):
        if x not in tied: cv2.line(img, (int(xs[x]), int(y0)), (int(xs[x]), int(y1)), tuple(cord_c), 3, cv2.LINE_AA)
for x in range(N):                                                            # fringe
    cv2.line(img, (int(xs[x]), int(ypos(ROWS))), (int(xs[x] + 3 * np.sin(x)), int(ypos(ROWS) + 50)), tuple(cord_c), 3, cv2.LINE_AA)
img = np.clip(img, 0, 1)

# Cavandoli swatch
CS = 26
cav = np.ones((CR * CS, CC * CS, 3)) * 0.9
colA, colB = np.array([0.70, 0.18, 0.22]), np.array([0.92, 0.88, 0.78])
for r, c, kind in instr:
    col = colA if kind == "vertical" else colB
    x0, y0 = c * CS, r * CS
    if kind == "vertical":
        for k in range(2): cv2.ellipse(cav, (x0 + CS // 2, y0 + CS // 4 + k * CS // 2), (CS // 2 - 2, CS // 4 - 1), 0, 0, 360, tuple(col * 0.85), -1, cv2.LINE_AA)
    else:
        for k in range(2): cv2.ellipse(cav, (x0 + CS // 4 + k * CS // 2, y0 + CS // 2), (CS // 4 - 1, CS // 2 - 2), 0, 0, 360, tuple(col * 0.85), -1, cv2.LINE_AA)
    cv2.rectangle(cav, (x0 + 4, y0 + 4), (x0 + CS - 4, y0 + CS - 4), tuple(col), -1)
# 7. the swatch reads back as the chart
samp = np.array([[cav[r * CS + CS // 2, c * CS + CS // 2] for c in range(CC)] for r in range(CR)])
read = (np.linalg.norm(samp - colA, axis=-1) < np.linalg.norm(samp - colB, axis=-1)).astype(int)
check(5, "the Cavandoli swatch reads back as the chart", np.array_equal(read, chart), f"{int((read == chart).sum())}/{chart.size} cells match")

fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#ece8e0")
ax = fig.add_axes([0.01, 0.03, 0.38, 0.92]); ax.imshow(img); ax.set_title(f"{N} cords on a dowel, alternating square knots, fringe", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.42, 0.50, 0.30, 0.45]); ax.imshow(np.clip(cav, 0, 1)); ax.set_title(f"Cavandoli from a chart: {int(chart.sum())} vertical, {chart.size - int(chart.sum())} horizontal hitches", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.78, 0.55, 0.20, 0.36]); ax.plot(u_same, color="#888", label="same groups (sinnets)"); ax.plot(u_alt, color="#7a3a2a", label="alternating"); ax.plot(u_swap, color="#2a5a48", label="sinnets, roles swapped")
ax.set_xlabel("cord", fontsize=7); ax.set_ylabel("cm of cord used", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6); ax.set_title("cutting lengths", fontsize=8)
ax = fig.add_axes([0.76, 0.10, 0.22, 0.30]); ax.bar(range(CC), per_cord, color="#b9a888"); ax.set_xlabel("vertical cord", fontsize=7); ax.set_ylabel("cm", fontsize=7)
ax.tick_params(labelsize=6); ax.set_title(f"Cavandoli cords (holder {holder:.0f} cm)", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(6, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
