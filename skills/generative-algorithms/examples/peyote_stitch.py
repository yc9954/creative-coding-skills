"""Peyote (gourd) stitch: charting a picture onto the offset bead grid, even and odd counts, flat and tubular.

Source read: Wikipedia, Peyote stitch (an off-loom bead weaving technique, also called gourd stitch; worked with an
even or odd number of beads per row; flat strips, flat rounds or tubes; tubular peyote for pouches and bottle or fan
handle covers; fast peyote needs an even count; Peyote With A Twist and the Cellini spiral; finds in Tutankhamun's
tomb; brick stitch and square stitch listed as related techniques).

The source gives no geometry. Our model: beads sit in columns, and alternate columns are shifted by half a bead along
the column (the offset that makes peyote look like brickwork turned on its side); one pass of the needle adds a bead
to every other column. The picture, bead counts and palette are ours. Thread tension, bead size variation and the
real odd-count turnaround path are not modelled.
Run: python peyote_stitch.py --out peyote_stitch.png
"""
import argparse, sys, time
from math import gcd
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="peyote_stitch.png"); args = ap.parse_args()
FAILS = []
NCHECK = 4
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

# a smooth picture (our own): two diagonal bands and a disc, as a continuous function on [0,1]^2
def picture(u, v):
    band = 0.5 + 0.5 * np.cos(2 * np.pi * (u + 1.7 * v) * 3)
    disc = (np.hypot(u - 0.55, v - 0.45) < 0.22).astype(float)
    return np.clip(0.65 * band + 0.6 * disc, 0, 1)

COLS, ROWS = 24, 40
def centres(offset_aware):
    """Bead centres in picture coordinates; odd columns sit half a bead lower."""
    c, r = np.meshgrid(np.arange(COLS), np.arange(ROWS))
    u = (c + 0.5) / COLS
    v_true = (r + 0.5 + 0.5 * (c % 2)) / (ROWS + 0.5)
    v_sample = v_true if offset_aware else (r + 0.5) / (ROWS + 0.5)
    return u, v_true, v_sample

def render(vals, H=800, W=480):
    """Paint each bead as a rectangle at its true (offset) place, then compare against the picture."""
    img = np.zeros((H, W)); cw = W / COLS; rh = H / (ROWS + 0.5)
    for c in range(COLS):
        for r in range(ROWS):
            y0 = (r + 0.5 * (c % 2)) * rh
            img[int(round(y0)):int(round(y0 + rh)), int(round(c * cw)):int(round((c + 1) * cw))] = vals[r, c]
    return img

# 1. charting: sample the picture where each bead really sits, not on a square grid
H, W = 800, 480
gy, gx = np.mgrid[0:H, 0:W]
ref = picture((gx + 0.5) / W, (gy + 0.5) / H)
errs = {}
for aware in (True, False):
    u, vt, vs = centres(aware)
    vals = picture(u, vs)
    img = render(vals, H, W)
    m = img > -1
    rows_ok = (gy >= 0.5 * H / (ROWS + 0.5)) & (gy < H - 0.5 * H / (ROWS + 0.5))      # skip the ragged ends
    errs[aware] = float(np.abs(img - ref)[rows_ok].mean())
check(1, "charting onto peyote must sample the picture at the half-bead-shifted centres; a square-grid chart drawn as peyote smears diagonals",
      errs[True] < 0.85 * errs[False], f"mean error vs the picture: offset-aware {errs[True]:.3f}, square-grid chart {errs[False]:.3f}")

# 2. flat peyote: beads added per pass, even vs odd count
def flat_passes(n, rows=10):
    """Beads in each pass of flat peyote: every other column, alternating which half."""
    out = []
    for p in range(rows):
        cols = [c for c in range(n) if c % 2 == p % 2]
        out.append(len(cols))
    return out
pe, po = flat_passes(10), flat_passes(11)
check(2, "even-count flat peyote adds the same number of beads every pass; odd count alternates between two counts, so the two edges differ (the turnaround itself is not modelled)",
      len(set(pe)) == 1 and sorted(set(po)) == [5, 6],
      f"10 beads wide: passes of {pe[:4]}...; 11 wide: {po[:4]}...")

# 3. tubular peyote: the needle goes into every other column around the tube
def tube_path(n):
    """Columns visited when each new bead drops into the gap two columns on; a cycle shorter than n means rounds with a step-up."""
    seen, c = [], 0
    while c not in seen:
        seen.append(c); c = (c + 2) % n
    return seen
rows3 = {n: len(tube_path(n)) for n in (12, 13, 20, 21)}
check(3, "in a tube an even count closes after n/2 beads, so each round needs a step-up; an odd count passes every column before it closes, so it spirals",
      all(v == n // gcd(n, 2) for n, v in rows3.items()) and rows3[12] == 6 and rows3[13] == 13,
      ", ".join(f"{n} around: path closes after {v}" + (" (step-up)" if v < n else " (spiral)") for n, v in rows3.items()))

# ---------------- render ----------------
u, vt, vs = centres(True); vals = picture(u, vs)
palette = np.array([[0.12, 0.16, 0.35], [0.20, 0.45, 0.60], [0.85, 0.70, 0.30], [0.95, 0.93, 0.85]])
q = np.clip((vals * len(palette)).astype(int), 0, len(palette) - 1)
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#f4f1ea")
ax = fig.add_axes([0.02, 0.05, 0.25, 0.88]); ax.set_xlim(0, COLS); ax.set_ylim(ROWS + 1, -0.5); ax.set_aspect("equal"); ax.axis("off")
for c in range(COLS):
    for r in range(ROWS):
        y = r + 0.5 * (c % 2)
        ax.add_patch(plt.Rectangle((c + 0.06, y + 0.06), 0.88, 0.88, fc=palette[q[r, c]], ec="0.25", lw=0.3))
        ax.add_patch(plt.Rectangle((c + 0.42, y + 0.30), 0.16, 0.40, fc="0.92", ec="none", alpha=0.35))
ax.set_title("offset-aware chart (4 colours)", fontsize=9)
for i, aware in enumerate((True, False)):
    u_, vt_, vs_ = centres(aware)
    ax = fig.add_axes([0.29 + i * 0.17, 0.30, 0.16, 0.63]); ax.imshow(render(picture(u_, vs_), H, W), cmap="cividis", vmin=0, vmax=1); ax.axis("off")
    ax.set_title(f"{'offset-aware' if aware else 'square-grid'} chart, err {errs[aware]:.3f}", fontsize=8)
ax = fig.add_axes([0.29, 0.05, 0.33, 0.2]); ax.imshow(ref, cmap="cividis", aspect="auto"); ax.axis("off"); ax.set_title("target picture", fontsize=8)
ax = fig.add_axes([0.66, 0.42, 0.32, 0.5]); ax.set_aspect("equal"); ax.axis("off")
for j, n in enumerate((12, 13)):
    cx = 0.5 + j * 2.3; path = tube_path(n)
    for c in range(n):
        a = 2 * np.pi * c / n
        ax.add_patch(plt.Circle((cx + np.cos(a), np.sin(a)), 0.18, fc=("#c9a227" if c in path else "#cccccc"), ec="k", lw=0.5))
    for a_, b_ in zip(path, path[1:] + ([path[0]] if len(path) == n else [])):
        A, B = 2 * np.pi * a_ / n, 2 * np.pi * b_ / n
        ax.annotate("", (cx + 0.8 * np.cos(B), 0.8 * np.sin(B)), (cx + 0.8 * np.cos(A), 0.8 * np.sin(A)), arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.text(cx, -1.45, f"{n} around: {'step-up every' if len(path) < n else 'spiral, no'} round", ha="center", fontsize=8)
ax.set_xlim(-0.8, 4.2); ax.set_ylim(-1.7, 1.4); ax.set_title("tubular peyote: one pass of the needle", fontsize=9)
ax = fig.add_axes([0.68, 0.08, 0.28, 0.25]); ax.bar(np.arange(8) - 0.2, pe[:8], 0.4, label="10 wide"); ax.bar(np.arange(8) + 0.2, po[:8], 0.4, label="11 wide")
ax.set_xlabel("pass", fontsize=8); ax.set_ylabel("beads added", fontsize=8); ax.legend(fontsize=7); ax.tick_params(labelsize=7); ax.set_title("flat peyote: even vs odd count", fontsize=9)
fig.savefig(args.out, facecolor=fig.get_facecolor()); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(4, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
