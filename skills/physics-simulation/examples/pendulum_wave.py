"""Pendulum wave: 15 uncoupled pendulums whose lengths make them swing 51, 52, ..., 65 times in 60 s, so
they drift through travelling waves, standing waves and apparent chaos and line up again every minute
(the Harvard Natural Sciences Lecture Demonstrations apparatus; design credited to Ernst Mach).

Length for n swings in T seconds (small angles): L = g (T / (2 pi n))^2.
Real swings are wider than "small": the period grows with amplitude, T(theta0) = 2 pi sqrt(L/g) / M(1, cos(theta0/2))
with M the arithmetic-geometric mean (the AGM form of the elliptic-integral period). We integrate the full
pendulum equation theta'' = -(g/L) sin(theta) with RK4, check that formula, show how a 20 degree swing
ruins the realignment, and fix it by computing each length from the exact period at the chosen amplitude.

Run: python3 pendulum_wave.py --out pendulum_wave.png      (numpy + matplotlib, about 10 s)
"""
import argparse, math, sys, time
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
ap.add_argument("--out", default="pendulum_wave.png")
args = ap.parse_args()

G, TCYC = 9.81, 60.0
N = np.arange(51, 66)                          # swings per cycle, longest pendulum first

def agm(a, b):
    for _ in range(40):
        a, b = 0.5 * (a + b), math.sqrt(a * b)
    return a

def lengths_small():
    return G * (TCYC / (2 * np.pi * N)) ** 2

def lengths_exact(theta0):
    """Lengths whose large-amplitude period is exactly TCYC / n."""
    return G * (TCYC / N * agm(1.0, math.cos(theta0 / 2)) / (2 * np.pi)) ** 2

def swing(L, theta0, t_end, dt=2e-3, record_every=0):
    """RK4 for every pendulum at once, released from rest at theta0."""
    w2 = G / np.asarray(L)
    th = np.full(len(w2), float(theta0)); om = np.zeros(len(w2))
    rec = []
    steps = int(round(t_end / dt))
    for i in range(steps):
        def f(t_, o_):
            return o_, -w2 * np.sin(t_)
        a1, b1 = f(th, om)
        a2, b2 = f(th + .5 * dt * a1, om + .5 * dt * b1)
        a3, b3 = f(th + .5 * dt * a2, om + .5 * dt * b2)
        a4, b4 = f(th + dt * a3, om + dt * b3)
        th = th + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
        om = om + dt / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
        if record_every and (i + 1) % record_every == 0:
            rec.append(th.copy())
    return th, om, (np.array(rec) if record_every else None)

L = lengths_small()

# 1. Lengths: the longest swings 51 times a minute (1.176 s), the shortest 65 (0.923 s).
check(1, "lengths for 51..65 swings a minute", abs(2 * math.pi * math.sqrt(L[0] / G) - 60 / 51) < 1e-12 and abs(L[0] / L[-1] - (65 / 51) ** 2) < 1e-12,
      f"{L[0] * 100:.2f} cm down to {L[-1] * 100:.2f} cm, ratio (65/51)^2 = {L[0] / L[-1]:.4f}")

th0 = math.radians(2.0)
th60, om60, rec = swing(lengths_exact(th0), th0, TCYC, record_every=25)   # snapshots every 0.05 s; lengths tuned for 2 deg
ts = np.arange(1, rec.shape[0] + 1) * 0.05

# 2. Every pendulum is back where it started after 60 s (2 deg swing, lengths from the exact period).
err60 = np.abs(th60 - th0).max() / th0
check(2, "realignment after one cycle (2 deg)", err60 < 0.01, f"worst offset {err60 * 100:.3f}% of the amplitude at 60 s")

# 3. Half way, pendulums with an odd number of swings sit at the opposite extreme.
i30 = int(round(30 / 0.05)) - 1
half = rec[i30] / th0
want = np.cos(np.pi * N)                                         # n/2 cycles: +1 for even n, -1 for odd
check(3, "two interleaved rows at 30 s", np.abs(half - want).max() < 0.02,
      f"theta / theta0 at 30 s: {np.round(half, 2).tolist()}")

# 4. At 20 s (a third of the cycle) the line splits into three groups by n mod 3.
i20 = int(round(20 / 0.05)) - 1
third = rec[i20] / th0
grp = [third[N % 3 == k] for k in range(3)]
spread = max(np.ptp(g_) for g_ in grp)
check(4, "three groups at 20 s", spread < 0.03, f"values by n mod 3: {[round(float(g_.mean()), 3) for g_ in grp]}, spread inside a group {spread:.3f}")

# 5. Released from rest, the dance runs backward in the second half: theta(T - t) = theta(t).
t_a = 12.0
ia, ib = int(round(t_a / 0.05)) - 1, int(round((TCYC - t_a) / 0.05)) - 1
sym = np.abs(rec[ia] - rec[ib]).max() / th0
check(5, "time symmetry about the half cycle", sym < 0.02, f"max |theta(12 s) - theta(48 s)| = {sym * 100:.2f}% of the amplitude")

# 6. The AGM period matches the integrated period at large amplitude.
def measured_period(Lp, theta0):
    """Time between successive returns to the start, from zero crossings of the angular velocity."""
    w2 = G / Lp; th = theta0; om = 0.0; dt = 1e-4; t = 0.0; prev = om; turns = []
    while len(turns) < 3:
        def f(t_, o_):
            return o_, -w2 * math.sin(t_)
        a1, b1 = f(th, om); a2, b2 = f(th + .5 * dt * a1, om + .5 * dt * b1)
        a3, b3 = f(th + .5 * dt * a2, om + .5 * dt * b2); a4, b4 = f(th + dt * a3, om + dt * b3)
        th2 = th + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4); om2 = om + dt / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
        if om <= 0 < om2 or om >= 0 > om2:
            turns.append(t + dt * om / (om - om2))
        th, om, t = th2, om2, t + dt
    return 2 * (turns[2] - turns[1])
errs = []
for deg in (10, 60, 120):
    Tm = measured_period(1.0, math.radians(deg))
    Ta = 2 * math.pi * math.sqrt(1.0 / G) / agm(1.0, math.cos(math.radians(deg) / 2))
    errs.append((deg, Tm, Ta))
check(6, "large-amplitude period = 2 pi sqrt(L/g) / AGM(1, cos(theta0/2))", all(abs(a - b) / b < 1e-6 for _, a, b in errs),
      "; ".join(f"{d} deg: {a:.6f} s vs {b:.6f} s" for d, a, b in errs) + f" (small-angle {2 * math.pi / math.sqrt(G):.6f})")

# 7. A 20 degree swing on small-angle lengths drifts out of step; lengths from the exact period fix it.
big = math.radians(20)
thb, _, recb = swing(L, big, TCYC, record_every=25)
thc, _, recc = swing(lengths_exact(big), big, TCYC, record_every=25)
eb = np.abs(thb - big).max() / big; ec = np.abs(thc - big).max() / big
check(7, "amplitude-corrected lengths realign", eb > 0.3 and ec < 0.01,
      f"at 60 s the worst pendulum is off by {eb * 100:.0f}% of the 20 deg swing with small-angle lengths (a full half swing "
      f"behind), {ec * 100:.2f}% with every length shortened by {(1 - lengths_exact(big)[0] / L[0]) * 100:.2f}%")

# 8. The integrator keeps energy: relative drift over a minute.
e0 = G * (1 - math.cos(big))
_, omc, _ = swing(lengths_exact(big), big, TCYC)
e1 = 0.5 * lengths_exact(big) * omc ** 2 + G * (1 - np.cos(thc))
drift = np.abs(e1 - e0).max() / e0
check(8, "energy conserved by RK4", drift < 1e-7, f"worst relative energy change after 60 s: {drift:.1e}")

# 9. Spatial aliasing: at t = T/k + dt the row looks like a wave with k groups; at t just after 0 the phase
# advances by 2 pi t / T per pendulum, a travelling wave of wavelength T / t pendulums.
t_w = 4.0
iw = int(round(t_w / 0.05)) - 1
phase = 2 * np.pi * N * t_w / TCYC
pred = th0 * np.cos(phase)
werr = np.abs(rec[iw] - pred).max() / th0
check(9, "the row is a sampled cosine wave", werr < 0.02,
      f"at 4 s theta matches cos(2 pi n t / T) to {werr * 100:.2f}%; wavelength {TCYC / t_w:.0f} pendulums")

# ---------------------------------------------------------------- render
fig = plt.figure(figsize=(15, 9), facecolor="#f4efe6")
gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.1])
snap_t = [0.05, 4, 10, 20, 30, 45]
ax = fig.add_subplot(gs[0, :]); ax.set_facecolor("#fbf8f2")
for k, t in enumerate(snap_t):
    i = max(int(round(t / 0.05)) - 1, 0)
    ax.scatter(np.full(15, k * 0.28) + np.sin(rec[i] / th0 * 0.9) * 0.1, np.arange(15), s=40,
               c=np.arange(15), cmap="twilight", edgecolor="#333", lw=0.4)
    ax.text(k * 0.28, 15.3, f"t = {t:g} s", ha="center", fontsize=9)
ax.set_xlim(-0.15, 0.28 * 5 + 0.15); ax.set_ylim(-1, 16.5); ax.set_xticks([]); ax.set_yticks([])
ax.set_title("seen from above: each dot is a bob (51 swings/min at the bottom row, 65 at the top)", fontsize=10)
b = fig.add_subplot(gs[1, 0])
tk = np.arange(1, 59) * TCYC / 58               # strobe in step with the 58-swing pendulum (one flash per swing)
ik = np.clip(np.round(tk / 0.05).astype(int) - 1, 0, len(rec) - 1)
b.imshow((rec[ik] / th0).T, aspect="auto", origin="lower", cmap="RdBu", extent=(0, 60, 51 - .5, 65 + .5), interpolation="nearest")
b.set_xlabel("time, s (one flash per swing of the middle pendulum)"); b.set_ylabel("swings per minute")
b.set_title("strobed: the slow wave, mirrored about 30 s", fontsize=10)
c = fig.add_subplot(gs[1, 1]); c.set_facecolor("#fbf8f2")
c.plot(ts, recb[:, -1] / big, color="#c0392b", lw=0.6, label="20 deg, small-angle lengths")
c.plot(ts, recc[:, -1] / big, color="#2e5fa1", lw=0.6, label="20 deg, exact-period lengths")
c.set_xlim(54, 60); c.set_xlabel("time, s"); c.set_ylabel("theta / theta0 (65-swing bob)"); c.legend(fontsize=8)
c.set_title("wide swings fall behind", fontsize=10)
d = fig.add_subplot(gs[1, 2]); d.set_facecolor("#fbf8f2")
amps = np.linspace(1, 150, 80)
d.plot(amps, [1 / agm(1, math.cos(math.radians(a) / 2)) for a in amps], color="#333", label="exact (AGM)")
d.plot(amps, [1 + math.radians(a) ** 2 / 16 for a in amps], color="#e67e22", ls="--", label="1 + theta0^2 / 16")
d.scatter([e[0] for e in errs], [e[1] / (2 * math.pi / math.sqrt(G)) for e in errs], color="#c0392b", zorder=5, label="RK4 measured")
d.set_xlabel("amplitude, deg"); d.set_ylabel("period / small-angle period"); d.legend(fontsize=8); d.set_title("period grows with amplitude", fontsize=10)
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
