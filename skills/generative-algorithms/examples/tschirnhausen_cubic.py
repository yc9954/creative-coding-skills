"""Tschirnhausen cubic (de L'Hopital's cubic, trisectrix of Catalan):
r = a sec^3(theta/3), x = a(1 - 3t^2), y = a t(3 - t^2).

The page's equations were lost from the stored copy; the polar and
parametric forms, the implicit 27 y^2 = (x + 1)(8 - x)^2 in the mirrored
frame and the pursuit-curve formula are general knowledge or our
derivation, measured. Every property tested is one the page states.

Checks:
 1. forms and Pythagorean hodograph: the parametric points satisfy
    r = a sec^3(theta/3) with t = tan(theta/3), and the speed |r'(t)| is
    the polynomial 3a(1 + t^2) (the only cubic PH curve)
 2. node and curvature: one self-crossing, with 60 deg inside the loop;
    curvature never changes sign (no finite inflection) and peaks at the
    vertex
 3. equilateral triangles: every non-vertical line through the origin
    meets the curve three times and the three tangents there make an
    equilateral triangle
 4. pedals: the negative pedal of a parabola about its focus (envelope of
    lines through each point, perpendicular to the focal radius) is the
    cubic, and the pedal of the cubic about the origin lands back on the
    parabola
 5. radiodrome: a pursuer running twice as fast as a target on a straight
    line, always heading at it, traces the cubic (simulated, then mapped
    by a similarity onto 27 Y^2 = (X + 1)(8 - X)^2)
 6. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 6
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="tschirnhausen_cubic.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def cub(t): return np.c_[a*(1 - 3*t*t), a*t*(3 - t*t)]

# 1. forms and PH
t = np.linspace(-1.7, 1.7, 20001)          # |theta/3| < pi/2 needs |t| finite; this covers the loop and beyond
P = cub(t); r = np.hypot(*P.T); th = 3*np.arctan(t)
polar = np.max(np.abs(r - a/np.cos(th/3)**3) / r)
ang = np.max(np.abs(np.angle(np.exp(1j*(np.arctan2(P[:, 1], P[:, 0]) - th)))))
dP = np.gradient(P, t, axis=0, edge_order=2); speed = np.hypot(*dP.T)
ph = np.max(np.abs(speed - 3*a*(1 + t*t)) / speed)
check(1, "forms and PH", polar < 1e-12 and ang < 1e-12 and ph < 1e-6,
      f"points (a(1-3t^2), a t(3-t^2)) sit at angle 3 atan t to {ang:.1e} rad and radius a sec^3(theta/3) to {polar:.1e}; "
      f"finite-difference speed equals 3a(1+t^2) to {ph:.1e}")

# 2. node, inflections, vertex
tn = math.sqrt(3); Pn = cub(np.array([tn, -tn]))
d1 = np.array([-6*tn, 3 - 3*tn*tn]); d2 = np.array([6*tn, 3 - 3*tn*tn])
# inside angle: between the two branch directions as they leave the node into the loop (towards smaller |t|)
u1, u2 = -d1/np.linalg.norm(d1), d2/np.linalg.norm(d2)
inner = math.degrees(math.acos(np.clip(u1 @ u2, -1, 1)))
# count self-crossings: pairs (s, t) with s != t and equal points
tt = np.linspace(-4, 4, 4001); Q = cub(tt)
D = np.hypot(Q[:, None, 0] - Q[None, :, 0], Q[:, None, 1] - Q[None, :, 1])
close = np.argwhere((D < 2e-3) & (np.abs(tt[:, None] - tt[None, :]) > 0.5))
nodes = {tuple(np.round(Q[i], 1)) for i, j in close}
ddP = np.gradient(dP, t, axis=0, edge_order=2)
kn = dP[:, 0]*ddP[:, 1] - dP[:, 1]*ddP[:, 0]; kap = kn/speed**3
check(2, "node and curvature", abs(inner - 60) < 1e-9 and len(nodes) == 1 and np.all(kn[3:-3] > 0) and abs(t[np.argmax(kap)]) < 1e-3,
      f"self-crossings found: {sorted(nodes)} (t = +-sqrt3), angle inside the loop {inner:.9f} deg; curvature numerator min {kn[3:-3].min():.3f} > 0 "
      f"(no inflection), curvature peaks at t = {t[np.argmax(kap)]:.4f}, the vertex ({P[np.argmax(kap)][0]:.4f}, {P[np.argmax(kap)][1]:.1e})")

# 3. equilateral triangles
rows, worst = [], 0.0
for al_deg in (5, 23, 47, 71, 88, 113, 160):
    al = math.radians(al_deg)
    # (1 - 3t^2) sin al - t (3 - t^2) cos al = 0
    roots = np.roots([math.cos(al), -3*math.sin(al), -3*math.cos(al), math.sin(al)])
    roots = np.sort(roots[np.abs(roots.imag) < 1e-9].real)
    dirs = np.degrees(np.arctan2(3 - 3*roots**2, -6*roots)) % 180
    diffs = sorted((dirs[i] - dirs[j]) % 180 for i in range(3) for j in range(i + 1, 3))
    err = max(min(abs(d - 60), abs(d - 120)) for d in diffs)
    worst = max(worst, err if len(roots) == 3 else 99)
    rows.append(f"{al_deg} deg: {len(roots)} points, tangent directions {np.round(np.sort(dirs), 4).tolist()}")
check(3, "equilateral triangles", worst < 1e-9, "; ".join(rows[:3]) + f"; worst gap from 60/120 deg over 7 lines {worst:.1e}")

# 4. pedals
# parabola with focus O and vertex (a, 0), opening towards -x: y^2 = 4a(a - x)
s = np.linspace(-8, 8, 40001)
Pp = np.c_[a - s*s/(4*a), s]; dPp = np.c_[-s/(2*a), np.ones_like(s)]
# envelope of lines X . P = |P|^2 (through P, perpendicular to OP): solve [P; P'] X = [|P|^2; 2 P.P']
det = Pp[:, 0]*dPp[:, 1] - Pp[:, 1]*dPp[:, 0]
b1, b2 = np.sum(Pp*Pp, axis=1), 2*np.sum(Pp*dPp, axis=1)
X = np.c_[(b1*dPp[:, 1] - Pp[:, 1]*b2)/det, (Pp[:, 0]*b2 - b1*dPp[:, 0])/det]
rX = np.hypot(*X.T); thX = np.arctan2(X[:, 1], X[:, 0])
# the envelope passes the angle pi at the node branch; unwrap along the curve before dividing by 3
thu = np.unwrap(thX); thu -= 2*math.pi*np.round(thu[len(thu)//2]/(2*math.pi))
Aest = rX*np.cos(thu/3)**3
negp = np.ptp(Aest)/np.mean(Aest)
# pedal of the cubic about O: foot of the perpendicular from O to each tangent
T = dP/np.linalg.norm(dP, axis=1)[:, None]
feet = P - np.sum(P*T, axis=1)[:, None]*T
# which parabola? fit y^2 = 4 g (x + g) (focus O, opening some way)
gfit = np.linalg.lstsq(np.c_[4*feet[:, 0] + 0*feet[:, 0], 4*np.ones(len(feet))], feet[:, 1]**2, rcond=None)[0]
pres = np.max(np.abs(feet[:, 1]**2 - (gfit[0]*4*feet[:, 0] + 4*gfit[1]))) / np.max(feet[:, 1]**2)
check(4, "pedals", negp < 1e-9 and abs(np.mean(Aest) - a) < 1e-9 and pres < 1e-9 and abs(gfit[0] + a) < 1e-9,
      f"negative pedal of y^2 = 4a(a - x): r cos^3(theta/3) = {np.mean(Aest):.9f} (a = {a}), spread {negp:.1e}; "
      f"pedal of the cubic: feet on y^2 = 4g x + 4g^2 with g = {gfit[0]:.6f} (the same parabola), residual {pres:.1e}")

# 5. radiodrome
v_target, ratio = 1.0, 2.0
tgt = np.array([0.0, 0.0]); pur = np.array([1.0, 0.0]); path = [pur.copy()]
dt = 2e-6
for step in range(int(0.66/dt)):
    d = tgt - pur; dist = np.hypot(*d)
    if dist < 1e-4: break
    pur = pur + ratio*v_target*dt*d/dist; tgt = tgt + np.array([0.0, v_target*dt])
    if step % 200 == 0: path.append(pur.copy())
path = np.array(path)
# pursuer starts at (1, 0), target runs up the y axis; known form x = u^2, y = (u^3 - 3u + 2)/3 with u = sqrt(x)
u = np.sqrt(path[:, 0]); yform = (u**3 - 3*u + 2)/3
pform = np.max(np.abs(path[:, 1] - yform))
Xs, Ys = 3*path[:, 0] - 1, -(3*path[:, 1] - 2)        # similarity onto the cubic's frame
imp = np.max(np.abs(27*Ys**2 - (Xs + 1)*(8 - Xs)**2))
check(5, "radiodrome", pform < 5e-5 and imp < 5e-3,
      f"{len(path)} pursuit points from step-by-step chasing at speed ratio 2: off y = (u^3 - 3u + 2)/3, u = sqrt(x), by {pform:.1e}; "
      f"after scaling by 3 and mirroring, 27 Y^2 = (X + 1)(8 - X)^2 to {imp:.1e}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
tc = np.linspace(-3.3, 3.3, 3000); C = cub(tc)
ax = axs[0]; ax.plot(C[:, 0], C[:, 1], color="#f5a623", lw=2)
al = math.radians(23); roots = np.roots([math.cos(al), -3*math.sin(al), -3*math.cos(al), math.sin(al)]).real
ax.plot([-12*math.cos(al), 12*math.cos(al)], [-12*math.sin(al), 12*math.sin(al)], color="#3a3f47")
lines = []
for r0 in roots:
    p0 = cub(np.array([r0]))[0]; d0 = np.array([-6*r0, 3 - 3*r0*r0]); d0 /= np.linalg.norm(d0); lines.append((p0, d0))
    ax.plot(*p0, "o", color="#ef5350", ms=5)
for i in range(3):
    (p1, e1), (p2, e2) = lines[i], lines[(i + 1) % 3]
    M = np.c_[e1, -e2]; lam = np.linalg.solve(M, p2 - p1); q = p1 + lam[0]*e1
    for (pp, ee) in (lines[i], lines[(i + 1) % 3]): pass
    ax.plot(*q, "^", color="#4ecdc4", ms=6)
tri = []
for i in range(3):
    (p1, e1), (p2, e2) = lines[i], lines[(i + 1) % 3]
    lam = np.linalg.solve(np.c_[e1, -e2], p2 - p1); tri.append(p1 + lam[0]*e1)
tri = np.array(tri + [tri[0]]); ax.plot(tri[:, 0], tri[:, 1], color="#4ecdc4", lw=1.2)
ax.set_xlim(-12, 6); ax.set_ylim(-9, 9); ax.set_title("node at 60 deg; tangents make equilateral triangles", color="#e6e6e6", fontsize=10)
ax = axs[1]; sel = slice(None, None, 400)
for j in range(0, len(s), 1600):
    p = Pp[j]; n = np.array([-p[1], p[0]]); n /= np.linalg.norm(n)
    ax.plot([p[0] - 6*n[0], p[0] + 6*n[0]], [p[1] - 6*n[1], p[1] + 6*n[1]], color="#3a3f47", lw=0.5)
ax.plot(Pp[:, 0], Pp[:, 1], color="#4ecdc4", lw=1.5); ax.plot(X[:, 0], X[:, 1], color="#f5a623", lw=2); ax.plot(0, 0, "o", color="#ef5350")
ax.set_xlim(-4, 4); ax.set_ylim(-4, 4); ax.set_title("negative pedal of a parabola about its focus", color="#e6e6e6", fontsize=10)
ax = axs[2]; ax.plot(path[:, 0], path[:, 1], color="#f5a623", lw=2); ax.axvline(0, color="#4ecdc4", lw=1.5)
for j in range(0, len(path), max(1, len(path)//8)):
    tj = j*200*dt; ax.plot([path[j, 0], 0], [path[j, 1], tj], color="#3a3f47", lw=0.8)
ax.set_title("pursuit at double speed (radiodrome)", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
