"""Matplotlib as an art tool: 'Unknown Pleasures'-style ridgelines from synthetic pulse data.
Each row is a noisy pulse profile; rows are offset vertically and each one is filled with the
background colour so it hides the rows behind it (painter's-algorithm occlusion).
Usage: python3 mpl_ridgelines.py --out ridgelines.png [--svg ridgelines.svg]
"""
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")                     # headless backend: no display needed
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="mpl_ridgelines.png")
ap.add_argument("--svg", default=None)
ap.add_argument("--seed", type=int, default=1919)
a = ap.parse_args()
rng = np.random.default_rng(a.seed)

ROWS, N = 64, 300
x = np.linspace(-1, 1, N)
env = np.exp(-(x / 0.22) ** 2)                               # pulses live in the middle
data = np.empty((ROWS, N))
for r in range(ROWS):
    peaks = sum(rng.uniform(0.3, 1.0) * np.exp(-((x - rng.normal(0, 0.12)) / rng.uniform(0.02, 0.06)) ** 2)
                for _ in range(rng.integers(2, 6)))
    noise = np.convolve(rng.normal(0, 0.04, N), np.ones(5) / 5, mode="same")   # smoothed noise
    data[r] = env * peaks * 3.2 + noise + 0.02 * rng.normal(size=N)

BG, FG, SPACING = "#0d0d0d", "#f2f2f2", 0.55
fig = plt.figure(figsize=(8, 10), dpi=150, facecolor=BG)
ax = fig.add_axes([0.12, 0.06, 0.76, 0.88], facecolor=BG)
lines = 0
for r in range(ROWS):                     # back (top) to front (bottom); later rows cover earlier ones
    y = data[r] + (ROWS - r) * SPACING
    ax.fill_between(x, y, (ROWS - r) * SPACING - 1, color=BG, zorder=r * 2, linewidth=0)
    ax.plot(x, y, color=FG, linewidth=1.0, zorder=r * 2 + 1, solid_capstyle="round")
    lines += 1
ax.set_xlim(-1.05, 1.05)
ax.set_ylim(-0.5, ROWS * SPACING + data[0].max() + 0.5)   # room for the back row's peaks
ax.axis("off")
fig.savefig(a.out, facecolor=BG)
if a.svg:
    fig.savefig(a.svg, facecolor=BG)      # vector copy; for a pen plotter see the plotter-svg skill

# checks: one line per row, all pulse energy is central, image not blank
centre = np.abs(x) < 0.5
share = np.abs(data[:, centre]).sum() / np.abs(data).sum()
img = plt.imread(a.out)
print({"example": "mpl_ridgelines", "rows": ROWS, "lines": lines, "central_energy_share": round(float(share), 3),
       "png": f"{img.shape[1]}x{img.shape[0]}"})
assert lines == ROWS and share > 0.8 and img.std() > 0.05
