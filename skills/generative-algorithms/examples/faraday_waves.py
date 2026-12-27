"""Faraday waves: half-frequency standing waves on a shaken liquid, from a Floquet stability chart to pattern art.

Sources read: Wikipedia, Faraday wave (nonlinear standing waves on a liquid in a vibrating container, first described
by Faraday in 1831; the pattern oscillates at half the driving frequency; related to parametric resonance; stripes,
close-packed hexagons, squares or quasiperiodic patterns). Wikipedia, Mathieu function (Mathieu's equation with real
parameters a, q; Floquet theory; parametric resonance; solutions of even order have period pi and of odd order
period 2 pi). Wikipedia, Capillary wave (gravity-capillary dispersion; for air-water the minimum phase speed is
0.23 m/s at a wavelength of 1.7 cm). The formulas did not come through in the copies we read, so every formula here
is our own and is checked against the numbers the pages do give.

Our model (own code, numpy): deep, inviscid water with omega^2 = g k + sigma k^3 / rho. Shaking the container with
acceleration F cos(Omega t) turns g into g - F cos(Omega t), so one surface mode obeys a damped Mathieu equation
x'' + 2 gamma x' + (a - 2 q cos 2 tau) x = 0 with tau = Omega t / 2, a = 4 omega_k^2 / Omega^2, q = 2 k F / Omega^2.
We get the stability chart from the Floquet monodromy matrix and draw patterns as sums of N standing waves.

Run: python3 faraday_waves.py --out faraday_waves.png      (numpy + matplotlib, about 20 s)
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
ap.add_argument("--out", default="faraday_waves.png")
args = ap.parse_args()

G, SIG, RHO = 9.81, 0.072, 1000.0                  # our water values (SI)
omega = lambda k: np.sqrt(G * k + SIG * k ** 3 / RHO)

# [1] the dispersion law reproduces the page's 1.7 cm and 0.23 m/s minimum phase speed
k = np.linspace(50, 2000, 200001); c = omega(k) / k
km = k[np.argmin(c)]
check(1, "omega^2 = g k + sigma k^3 / rho gives the page's minimum phase speed 0.23 m/s at 1.7 cm", abs(2 * np.pi / km - 0.017) < 0.0005 and abs(c.min() - 0.23) < 0.005,
      f"minimum {c.min():.4f} m/s at wavelength {200 * np.pi / km:.3f} cm")

def monodromy(a, q, gamma=0.0, steps=400):
    """Integrate x'' + 2 gamma x' + (a - 2 q cos 2t) x = 0 over one forcing period pi, vectorised over arrays a, q."""
    a, q = np.broadcast_arrays(np.asarray(a, float), np.asarray(q, float))
    Y = np.zeros(a.shape + (2, 2)); Y[..., 0, 0] = 1; Y[..., 1, 1] = 1
    h = np.pi / steps
    def f(t, Y):
        x, v = Y[..., 0, :], Y[..., 1, :]
        acc = -2 * gamma * v - ((a - 2 * q * np.cos(2 * t))[..., None]) * x
        return np.stack([v, acc], -2)
    t = 0.0
    for _ in range(steps):
        k1 = f(t, Y); k2 = f(t + h / 2, Y + h / 2 * k1); k3 = f(t + h / 2, Y + h / 2 * k2); k4 = f(t + h, Y + h * k3)
        Y = Y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); t += h
    return Y
def multipliers(M):
    tr = M[..., 0, 0] + M[..., 1, 1]; det = M[..., 0, 0] * M[..., 1, 1] - M[..., 0, 1] * M[..., 1, 0]
    disc = np.sqrt((tr / 2) ** 2 - det + 0j)
    return tr / 2 + disc, tr / 2 - disc, tr

# stability chart
A, Q = np.meshgrid(np.linspace(-1, 12, 521), np.linspace(0, 6, 241))
Mchart = monodromy(A, Q)
m1, m2, trc = multipliers(Mchart)
unstable = np.maximum(np.abs(m1), np.abs(m2)) > 1 + 1e-6

# [2] at small q the instability tongues sit on a = 1, 4, 9 (n^2)
a_line = np.linspace(0.2, 10.5, 4121)
_, _, tr_small = multipliers(monodromy(a_line, np.full_like(a_line, 0.15)))
un = np.abs(tr_small) > 2
edges = np.flatnonzero(np.diff(un.astype(int)))
bands = [(a_line[edges[i] + 1], a_line[edges[i + 1]]) for i in range(0, len(edges) - 1, 2)]
centres = [round((lo + hi) / 2, 2) for lo, hi in bands]
check(2, "at q = 0.15 the unstable bands of the Mathieu equation are centred on a = n^2", len(centres) >= 2 and abs(centres[0] - 1) < 0.05 and abs(centres[1] - 4) < 0.15,
      f"unstable bands {[(round(float(lo), 3), round(float(hi), 3)) for lo, hi in bands]} (widths shrink fast with n, so a = 9 is too thin to resolve at this q)")

# [3] the first tongue has a negative multiplier: the response flips sign every forcing period (half frequency)
_, _, tr1 = multipliers(monodromy(1.0, 0.3)); _, _, tr2 = multipliers(monodromy(4.0, 1.5))
check(3, "first tongue: trace < -2 (x(t + pi) = -|mu| x(t), period 2 pi, half the drive); second tongue: trace > 2 (period pi)",
      tr1 < -2 and tr2 > 2, f"trace at (a, q) = (1, 0.3): {float(tr1):.3f}; at (4, 1.5): {float(tr2):.3f}")

# [4] a direct simulation in the first tongue answers at exactly half the forcing frequency
def simulate(a, q, gamma, T=400, dt=0.01, x0=1e-6):
    n = int(T / dt); x, v = x0, 0.0; xs = np.empty(n)
    for i in range(n):
        t = i * dt
        def acc(t, x, v): return -2 * gamma * v - (a - 2 * q * np.cos(2 * t)) * x
        k1x, k1v = v, acc(t, x, v)
        k2x, k2v = v + dt / 2 * k1v, acc(t + dt / 2, x + dt / 2 * k1x, v + dt / 2 * k1v)
        k3x, k3v = v + dt / 2 * k2v, acc(t + dt / 2, x + dt / 2 * k2x, v + dt / 2 * k2v)
        k4x, k4v = v + dt * k3v, acc(t + dt, x + dt * k3x, v + dt * k3v)
        x, v = x + dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x), v + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        xs[i] = x
    return xs, dt
xs, dt = simulate(1.05, 0.4, 0.02)
seg = xs[len(xs) // 2:]; seg = seg / np.abs(seg).max()
spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))); fr = np.fft.rfftfreq(len(seg), dt)
f_peak, f_drive = fr[np.argmax(spec)], 2 / (2 * np.pi)
check(4, "a simulated mode in the first tongue grows and oscillates at half the forcing frequency", abs(xs[-1000:]).max() > 1e3 * 1e-6 and abs(f_peak / f_drive - 0.5) < 0.01,
      f"peak {f_peak:.4f} vs drive {f_drive:.4f} (ratio {f_peak / f_drive:.3f}); amplitude grew from 1e-6 to {abs(xs[-1000:]).max():.2e}")

# [5] damping lifts the tongue off the axis: onset needs q above about 2 gamma (our small-damping estimate)
gam = np.array([0.02, 0.05, 0.1])
qs = np.linspace(0, 0.5, 501)
qc = []
for g_ in gam:
    m = multipliers(monodromy(np.ones_like(qs), qs, g_))
    big = np.maximum(np.abs(m[0]), np.abs(m[1])) > 1
    qc.append(qs[np.argmax(big)])
qc = np.array(qc)
check(5, "with damping gamma the first tongue at a = 1 needs q above about 2 gamma", np.all(np.abs(qc / (2 * gam) - 1) < 0.1),
      ", ".join(f"gamma {g_}: q_c {q_:.3f} ({q_ / (2 * g_):.2f} x 2 gamma)" for g_, q_ in zip(gam, qc)))

# [6] wavelength selection: the first-tongue wave has omega_k = Omega / 2; higher drive frequency -> shorter waves
drives = np.array([20.0, 60.0, 120.0])
ksel = [k[np.argmin(np.abs(omega(k) - np.pi * f))] for f in drives]
lam = 2 * np.pi / np.array(ksel) * 1000
check(6, "the selected wave has half the drive frequency, and raising the drive shortens it below the 17 mm crossover", np.all(np.diff(lam) < 0) and lam[-1] < 17,
      ", ".join(f"{f:.0f} Hz drive -> {l:.2f} mm waves at {f / 2:.0f} Hz" for f, l in zip(drives, lam)))

# [7] patterns: N standing waves at equal angles; FFT shows 2N peaks; N = 2 is periodic, N = 4 is not
n = 512; L = 32 * np.pi                                     # 2 pi spans exactly 32 pixels
X, Y = np.meshgrid(np.linspace(0, L, n, endpoint=False), np.linspace(0, L, n, endpoint=False))
def pattern(N):
    return sum(np.cos(np.cos(np.pi * j / N) * X + np.sin(np.pi * j / N) * Y) for j in range(N))
pats = {N: pattern(N) for N in (1, 2, 3, 4, 5)}
def peaks(P):
    S = np.abs(np.fft.fft2(P)); return int((S > 0.25 * S.max()).sum())
pk = {N: peaks(pats[N]) for N in (1, 2)}
def best_shift(P, shift_max=40):
    """Smallest mismatch over integer shifts away from the origin (relative)."""
    best = 9.0
    for dy in range(0, shift_max):
        for dx in range(-shift_max, shift_max):
            if dy == 0 and dx <= 4: continue
            best = min(best, float(np.abs(np.roll(np.roll(P, dy, 0), dx, 1) - P).mean() / np.abs(P).mean()))
    return best
step = n / 16                                                 # 2 pi in pixels
mis2 = float(np.abs(np.roll(P2 := pats[2], int(round(step)), 1) - P2).mean() / np.abs(P2).mean())
mis8 = best_shift(pats[4][:256, :256])
check(7, "N = 1, 2 give 2 and 4 Fourier peaks; squares repeat under a shift of 2 pi, the 8-fold N = 4 pattern repeats under no small shift",
      pk == {1: 2, 2: 4} and mis2 < 1e-6 and mis8 > 0.05, f"peaks {pk}; square mismatch after one wavelength {mis2:.1e}; best 8-fold self-match over shifts up to 40 px {mis8:.3f}")

# [8] symmetry: N standing waves at equal angles are unchanged by a turn of pi / N, not by a turn of pi / (2N)
rng = np.random.default_rng(0); pts = rng.uniform(-30, 30, (2000, 2))
def P(N, x, y): return sum(np.cos(np.cos(np.pi * j / N) * x + np.sin(np.pi * j / N) * y) for j in range(N))
def turned(N, ang):
    c, s = np.cos(ang), np.sin(ang); x, y = pts[:, 0], pts[:, 1]
    return float(np.abs(P(N, c * x - s * y, s * x + c * y) - P(N, x, y)).max())
sym = {N: (turned(N, np.pi / N), turned(N, np.pi / (2 * N))) for N in (2, 3, 4, 5)}
check(8, "squares, hexagons and the 8- and 10-fold patterns are unchanged by a turn of pi/N and changed by half that",
      all(s[0] < 1e-9 and s[1] > 0.5 for s in sym.values()), ", ".join(f"N={N}: {s[0]:.0e} / {s[1]:.2f}" for N, s in sym.items()))

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#0b0d12")
ax = fig.add_axes([0.04, 0.12, 0.3, 0.78], facecolor="#0b0d12")
ax.contourf(A, Q, unstable.astype(float), levels=[0.5, 1.5], colors=["#2a6fd6"])
ax.set_xlabel("a = 4 omega_k^2 / Omega^2", color="#ccc"); ax.set_ylabel("q (drive)", color="#ccc"); ax.tick_params(colors="#ccc")
for nn in (1, 4, 9): ax.axvline(nn, color="#888", lw=0.6, ls=":")
ax.set_title("Mathieu stability chart (blue: waves grow)", color="#ddd")
for i, N in enumerate((1, 2, 3, 4, 5)):
    a2 = fig.add_axes([0.37 + (i % 3) * 0.21, 0.52 - (i // 3) * 0.45, 0.2, 0.4])
    a2.imshow(np.tanh(1.2 * pats[N][:256, :256]), cmap="twilight", interpolation="bilinear"); a2.set_axis_off()
    a2.set_title({1: "stripes", 2: "squares", 3: "hexagons", 4: "8-fold quasiperiodic", 5: "10-fold quasiperiodic"}[N], color="#ddd", fontsize=10)
a3 = fig.add_axes([0.82, 0.12, 0.16, 0.3], facecolor="#15171d")
tt = np.arange(len(xs)) * dt / np.pi
w_ = xs[-1600:]; env = np.array([np.abs(w_[max(0, i - 320):i + 320]).max() for i in range(len(w_))])
a3.plot(tt[-1600:], w_ / env, lw=1.2, label="wave (growth divided out)")
a3.plot(tt[-1600:], np.cos(2 * tt[-1600:] * np.pi), lw=0.6, alpha=0.7, label="drive")
a3.set_xlabel("time (drive periods)", color="#ccc", fontsize=8); a3.tick_params(colors="#ccc", labelsize=7); a3.legend(fontsize=7)
a3.set_title("one wave per two shakes", color="#ddd", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
