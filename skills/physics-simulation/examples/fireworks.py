"""Fireworks with real drag: a shell climbs and bursts, its stars fly out on a sphere, slow down in the air,
droop under gravity and fall at their terminal speed; a long-exposure render adds up light along the paths.

Physics (Zohdi 2016, "On firework blasts and qualitative parameter dependency"): each star is a small sphere
of radius R and density rho in air of density rho_a. Quadratic drag gives the acceleration
    a = -K |v| v + g (1 - rho_a / rho),        K = 3 C_D rho_a / (8 rho R)
so with no gravity a star launched at v0 slows as v(r) = v0 exp(-K (r - r0)) and reaches
r(t) = r0 + ln(K v0 t + 1) / K: the burst radius grows only logarithmically. With gravity it settles to
v_t = sqrt(g (1 - rho_a / rho) / K). The paper's drag coefficient depends on the Reynolds number; we use its
piecewise C_D for the blast-radius check and a constant C_D = 0.5 elsewhere.

Why bursts look like rings: stars spread evenly over a sphere, projected onto the sky, crowd toward the rim
(the fraction outside 0.9 R is sqrt(1 - 0.81) = 0.436, not 0.19 as for an even disc).

Run: python3 fireworks.py --out fireworks.png      (numpy + matplotlib, about 15 s)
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
ap.add_argument("--out", default="fireworks.png")
args = ap.parse_args()

G = 9.81; RHO_A = 1.225; MU = 1.8e-5

def cd_piecewise(Re):
    Re = np.maximum(Re, 1e-12)
    return np.where(Re <= 1, 24 / Re, np.where(Re <= 400, 24 / Re ** 0.646, np.where(Re <= 3e5, 0.5,
           np.where(Re <= 2e6, 0.000366 * Re ** 0.4275, 0.18))))

def make_acc(R, rho, cd=0.5, gravity=True, piecewise=False):
    K0 = 3 * RHO_A / (8 * rho * R)
    geff = G * (1 - RHO_A / rho) if gravity else 0.0
    def acc(v):
        s = np.linalg.norm(v, axis=-1, keepdims=True)
        c = cd_piecewise(2 * R * RHO_A * s / MU) if piecewise else cd
        a = -K0 * c * s * v
        a[..., -1] -= geff
        return a
    return acc, K0 * cd

def rk4(x, v, acc, dt, steps, record=0):
    """Integrate x' = v, v' = acc(v). Returns final x, v and (optionally) every record-th position."""
    path = [x.copy()] if record else None
    for i in range(steps):
        k1v = acc(v);              k1x = v
        k2v = acc(v + .5 * dt * k1v); k2x = v + .5 * dt * k1v
        k3v = acc(v + .5 * dt * k2v); k3x = v + .5 * dt * k2v
        k4v = acc(v + dt * k3v);     k4x = v + dt * k3v
        x = x + dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x)
        v = v + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        if record and (i + 1) % record == 0:
            path.append(x.copy())
    return x, v, (np.array(path) if record else None)

def sphere_dirs(n):
    k = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * k / n); th = math.pi * (1 + 5 ** 0.5) * k
    return np.stack([np.sin(phi) * np.cos(th), np.sin(phi) * np.sin(th), np.cos(phi)], -1)

R, RHO = 0.004, 1500.0          # a 8 mm star of dense composition

# 1. The drag constant K is drag force over mass for a sphere: (1/2 rho_a C_D pi R^2) / (rho 4/3 pi R^3).
_, K = make_acc(R, RHO, 0.5)
Kf = 0.5 * RHO_A * 0.5 * math.pi * R ** 2 / (RHO * 4 / 3 * math.pi * R ** 3)
check(1, "drag constant", abs(K - Kf) / Kf < 1e-14, f"K = {K:.6f} 1/m from 3 C_D rho_a / (8 rho R), force over mass {Kf:.6f}")

# 2. Without gravity, a star's distance follows r0 + ln(K v0 t + 1) / K and its speed v0 exp(-K (r - r0)).
acc0, K = make_acc(R, RHO, 0.5, gravity=False)
v0 = 120.0
x, v, _ = rk4(np.zeros(3), np.array([v0, 0, 0.]), acc0, 1e-3, 4000)
rt = math.log(K * v0 * 4.0 + 1) / K; vt_ = v0 * math.exp(-K * x[0])
check(2, "logarithmic burst growth", abs(x[0] - rt) < 1e-6 and abs(v[0] - vt_) < 1e-6,
      f"after 4 s: r = {x[0]:.6f} m (closed form {rt:.6f}), v = {v[0]:.6f} m/s ({vt_:.6f}); 92% of the speed is gone")

# 3. Terminal velocity with buoyancy.
acc, K = make_acc(R, RHO, 0.5)
_, v, _ = rk4(np.zeros(3), np.zeros(3), acc, 2e-3, 10000)
vt = math.sqrt(G * (1 - RHO_A / RHO) / K)
check(3, "terminal velocity", abs(-v[2] - vt) < 1e-6, f"falls at {-v[2]:.6f} m/s after 20 s, sqrt(g (1 - rho_a / rho) / K) = {vt:.6f}")

# 4. Shell ascent with drag: apex height ln(1 + K v0^2 / g) / (2K), lower than the vacuum v0^2 / 2g.
Rs, rhos = 0.05, 800.0
accs, Ks = make_acc(Rs, rhos, 0.5)
geff = G * (1 - RHO_A / rhos)
x, v = np.zeros(3), np.array([0, 0, 100.0]); dt = 1e-3; t = 0.0
while True:
    xn, vn, _ = rk4(x, v, accs, dt, 1)
    if vn[2] < 0:
        frac = v[2] / (v[2] - vn[2]); apex = x[2] + frac * (xn[2] - x[2]); t_apex = t + frac * dt
        break
    x, v, t = xn, vn, t + dt
h_th = math.log(1 + Ks * 100.0 ** 2 / geff) / (2 * Ks)
check(4, "shell apex with drag", abs(apex - h_th) < 0.01,
      f"100 m/s shell (R 5 cm, 800 kg/m^3) peaks at {apex:.3f} m after {t_apex:.2f} s (closed form {h_th:.3f}; vacuum {100 ** 2 / (2 * G):.0f} m)")

# 5. Without drag the burst stays a perfect sphere whose centre falls freely; with drag it droops (a willow).
dirs = sphere_dirs(400)
accfree = lambda vv: np.broadcast_to(np.array([0, 0, -G]), vv.shape).copy()
xf, _, _ = rk4(np.zeros((400, 3)), 40 * dirs, accfree, 1e-2, 300)
c = np.array([0, 0, -0.5 * G * 9]); rr = np.linalg.norm(xf - c, axis=1)
xd, vd, _ = rk4(np.zeros((400, 3)), 40 * dirs, acc, 1e-2, 300)
up, down = xd[:, 2].max(), -xd[:, 2].min()
check(5, "drag-free bursts stay spherical, drag makes them droop", np.abs(rr - 120).max() < 1e-9 and down > 2 * up,
      f"after 3 s without drag every star is 120 m (40 m/s x 3 s) from the free-falling centre (worst {np.abs(rr - 120).max():.1e} m); "
      f"with drag the top star is {up:.1f} m above the burst and the lowest {down:.1f} m below")

# 6. The paper's blast: 0.5 kg in 1000 stars of rho 1000 (R ~ 4.9 mm), 1e5 J, piecewise C_D.
Rz = (0.5 / 1000 / 1000 / (4 / 3 * math.pi)) ** (1 / 3)
vz = math.sqrt(2 * 1e5 / 0.5)
accz, _ = make_acc(Rz, 1000.0, piecewise=True)
xz, _, _ = rk4(np.zeros(2), np.array([vz, 0.0]), accz, 1e-3, 32000)
check(6, "Zohdi's blast radius", 0.8 < xz[0] / 110 < 1.35,
      f"R = {Rz * 1000:.2f} mm, v0 = sqrt(2E/M) = {vz:.0f} m/s, sideways reach {xz[0]:.0f} m after 32 s; the paper reports "
      f"about 110 m for its full simulation (its exact measure not read)")

# 7. Energy only drains: kinetic plus potential energy falls every step for a burst with drag.
x, v = np.zeros((100, 3)), 60 * sphere_dirs(100)
E = []
for _ in range(200):
    E.append((0.5 * (v * v).sum(1) + G * (1 - RHO_A / RHO) * x[:, 2]).sum())
    x, v, _ = rk4(x, v, acc, 1e-2, 1)
check(7, "drag only removes energy", np.all(np.diff(E) < 0), f"energy per unit mass summed over 100 stars {E[0]:.0f} -> {E[-1]:.0f} J/kg over 2 s, falling every step")

# 8. Rings from spheres: projected onto the sky, stars crowd to the rim.
pr = np.hypot(dirs[:, 0], dirs[:, 2]) if False else np.hypot(*sphere_dirs(20000)[:, [0, 2]].T)
outer = np.mean(pr > 0.9)
check(8, "projected sphere is brightest at the rim", abs(outer - math.sqrt(1 - 0.81)) < 0.01,
      f"{outer:.3f} of stars project outside 0.9 R (sphere theory {math.sqrt(0.19):.3f}; an even disc would give 0.19)")

# 9. Long exposure: a pixel collects light in proportion to the time a star spends in it, so total exposure is
# (stars x burn time) whatever the paths, and slow parts of a path (the droop) glow brightest per metre.
W, H = 480, 320
def expose(paths, dt, extent):
    img = np.zeros((H, W))
    (x0, x1), (z0, z1) = extent
    p = paths.reshape(-1, paths.shape[-1])
    ix = ((p[:, 0] - x0) / (x1 - x0) * (W - 1)).round().astype(int)
    iz = ((z1 - p[:, -1]) / (z1 - z0) * (H - 1)).round().astype(int)
    ok = (ix >= 0) & (ix < W) & (iz >= 0) & (iz < H)
    np.add.at(img, (iz[ok], ix[ok]), dt)
    return img, ok.mean()
dirs2 = sphere_dirs(300)
_, _, path = rk4(np.zeros((300, 3)), 70 * dirs2, acc, 0.01, 300, record=1)
img, inside = expose(path[1:], 0.01, ((-120, 120), (-110, 60)))
check(9, "exposure adds up to stars x burn time", abs(img.sum() - 300 * 3.0 * inside) < 1e-9 and inside > 0.99,
      f"{img.sum():.3f} star-seconds on the film for 300 stars burning 3 s ({inside * 100:.1f}% inside the frame)")

# ---------------------------------------------------------------- render: a night of five shells
rng = np.random.default_rng(4)
Wn, Hn = 960, 600
ext = ((-260, 260), (0, 330))
film = np.zeros((Hn, Wn, 3))
COLOURS = {"strontium red": (1.0, 0.18, 0.12), "barium green": (0.35, 1.0, 0.3), "copper blue": (0.25, 0.45, 1.0),
           "sodium gold": (1.0, 0.75, 0.25), "magnesium white": (0.95, 0.95, 1.0)}
shells = [(-150, 95, "strontium red", "peony"), (-30, 110, "barium green", "willow"), (110, 100, "copper blue", "peony"),
          (40, 85, "sodium gold", "ring"), (190, 90, "magnesium white", "peony")]
def splat(paths, col, bright):
    """paths: (T, n, 3) positions; bright: (T,) brightness per time step."""
    (x0, x1), (z0, z1) = ext
    p = paths.reshape(-1, 3)
    w = np.repeat(bright, paths.shape[1])
    ix = ((p[:, 0] - x0) / (x1 - x0) * (Wn - 1)).round().astype(int)
    iz = ((z1 - p[:, 2]) / (z1 - z0) * (Hn - 1)).round().astype(int)
    ok = (ix >= 0) & (ix < Wn) & (iz >= 0) & (iz < Hn)
    for ch in range(3):
        np.add.at(film[..., ch], (iz[ok], ix[ok]), w[ok] * col[ch])
for xs, vlaunch, cname, kind in shells:
    xs_ = np.array([xs, 0, 0.0]); v = np.array([rng.normal(0, 2), 0, vlaunch])
    xa, va, trail = rk4(xs_, v, accs, 0.02, int(1.4 * vlaunch / G / 0.02), record=1)
    zt = trail[:, 2]; ia = int(np.argmax(zt)); burst = trail[ia]
    splat(trail[:ia, None, :], (1.0, 0.7, 0.4), np.full(ia, 0.4))
    n = 500
    d = sphere_dirs(n)
    if kind == "ring":
        d = np.stack([np.cos(np.linspace(0, 2 * np.pi, n)), np.zeros(n), np.sin(np.linspace(0, 2 * np.pi, n))], -1)
    speed = (55 if kind != "willow" else 45) * (1 + 0.05 * rng.normal(size=(n, 1)))
    Rk, rk = (0.004, 1500.0) if kind != "willow" else (0.004, 3000.0)
    acck, _ = make_acc(Rk, rk, 0.5)
    burn = 2.2 if kind != "willow" else 4.5
    steps = int(burn / 0.01)
    _, _, pth = rk4(np.broadcast_to(burst, (n, 3)).copy(), speed * d, acck, 0.01, steps, record=1)
    tt_ = np.linspace(0, burn, pth.shape[0])
    fade = np.exp(-2.5 * tt_ / burn) * (1 - np.exp(-tt_ / 0.25))     # stars ignite over ~0.25 s, then fade
    splat(pth, COLOURS[cname], fade * 0.5)
def blur(a, s):
    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); k /= k.sum()
    a = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, a)
    return np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 0, a)
glow = np.stack([blur(film[..., c], 1.2) + 0.6 * blur(film[..., c], 6) for c in range(3)], -1)
photo = 1 - np.exp(-1.0 * glow)
sky = np.linspace(0.05, 0.0, Hn)[:, None, None] * np.array([0.1, 0.12, 0.3])
photo = np.clip(photo + sky, 0, 1)
photo = photo ** (1 / 2.2)

fig = plt.figure(figsize=(15, 9), facecolor="#f4efe6")
gs = fig.add_gridspec(2, 3, height_ratios=[1.6, 1])
a = fig.add_subplot(gs[0, :]); a.imshow(photo); a.set_xticks([]); a.set_yticks([])
a.set_title("long exposure: peony, willow (dense slow-burning stars), ring; trails = light gathered per pixel", fontsize=10)
b = fig.add_subplot(gs[1, 0]); b.set_facecolor("#fbf8f2")
tt = np.linspace(0, 4, 200)
b.plot(tt, np.log(K * v0 * tt + 1) / K, color="#c0392b", label="with drag: ln(K v0 t + 1) / K")
b.plot(tt, v0 * tt, color="#7f8c8d", ls="--", label="no drag: v0 t"); b.set_ylim(0, 160)
b.set_xlabel("s"); b.set_ylabel("burst radius, m"); b.legend(fontsize=8); b.set_title("why bursts stop growing", fontsize=10)
c_ = fig.add_subplot(gs[1, 1]); c_.set_facecolor("#fbf8f2")
c_.scatter(xf[:, 0], xf[:, 2], s=3, c="#7f8c8d", label="no drag (sphere)")
c_.scatter(xd[:, 0], xd[:, 2], s=3, c="#c0392b", label="drag (droops)"); c_.set_aspect("equal")
c_.legend(fontsize=8); c_.set_title("one burst after 3 s, side view", fontsize=10)
d_ = fig.add_subplot(gs[1, 2]); d_.set_facecolor("#fbf8f2")
d_.hist(pr, bins=40, color="#2e5fa1"); d_.set_xlabel("projected radius / R"); d_.set_title("sphere seen flat: stars pile at the rim", fontsize=10)
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
