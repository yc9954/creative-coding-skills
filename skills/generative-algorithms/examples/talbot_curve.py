"""Talbot's curve: the negative pedal of an ellipse x = a cos t, y = b sin t
about its centre.

Forms, cusps and nodes, area, length, curvature and tangential angle as
MathWorld states them; the node condition e^2 > 1/2 also from MacTutor.
The equidistance reading (half the curve) is MathWorld's; the numeric
checks are ours.

Checks:
 1. forms: MathWorld's three x-forms and three y-forms agree, and the
    envelope of the lines through each ellipse point P perpendicular to OP
    (P.X = |P|^2) matches them; the pedal of the result about O is the
    ellipse again
 2. cusps and nodes: speed zero at 4 parameters and 2 self-crossings when
    e^2 > 1/2; no cusps and no crossings when e^2 < 1/2 (measured: the cusps
    come and go with the nodes, at a^2 + b^2 = 3c^2)
 3. area and length: A = (10a^2 b^2 - a^4 - b^4) pi/(8ab) against the
    shoelace; s = 4 b K(e) equals the polyline length only when e^2 < 1/2.
    With cusps it equals the signed integral of the speed factor
    (a^2 + b^2 - 3c^2 cos 2t), so the arcs between cusps subtract (measured)
 4. curvature and tangential angle: |kappa(t)| matches MathWorld's kappa, but
    its sign flips at the cusps while the parametric signed curvature does
    not; phi(t) = atan(b tan t / a) is the direction of OP, i.e. the
    normal, so the tangent is phi + pi/2 (measured)
 5. equidistance: half the curve, on the arc between the nodes that passes
    through (0, b/2), lies as far from the centre as from the ellipse; on
    the discarded loops the ellipse is closer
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="talbot_curve.png")
args = ap.parse_args(); t0 = time.time()

def talbot(a, b, t):
    c2 = a*a - b*b; s, co = np.sin(t), np.cos(t)
    return (a*a + c2*s*s)*co/a, (a*a - 2*c2 + c2*s*s)*s/b

a, b = 1.0, 0.55; c = math.sqrt(a*a - b*b); e = c/a
t = np.linspace(0, 2*math.pi, 400001)[:-1]; s, co = np.sin(t), np.cos(t)

# 1. forms and the negative-pedal construction
x3 = a*co**3 + (2*a*a - b*b)*co*s*s/a; x4 = (a*a + c*c*s*s)*co/a; x5 = a*co*(1 + e*e*s*s)
y6 = b*s**3 + (2*b*b - a*a)*s*co*co/b; y7 = (a*a - 2*c*c + c*c*s*s)*s/b; y8 = a*s*(1 - 2*e*e + e*e*s*s)/math.sqrt(1 - e*e)
dform = max(np.max(np.abs(x3 - x4)), np.max(np.abs(x4 - x5)), np.max(np.abs(y6 - y7)), np.max(np.abs(y7 - y8)))
P = np.c_[a*co, b*s]; dP = np.c_[-a*s, b*co]                     # line P.X = P.P, derivative dP.X = 2 P.dP
M = np.stack([P, dP], 1); rhs = np.c_[np.sum(P*P, 1), 2*np.sum(P*dP, 1)]
E = np.linalg.solve(M, rhs[..., None])[..., 0]
X, Y = talbot(a, b, t)
denv = float(np.max(np.hypot(E[:, 0] - X, E[:, 1] - Y)))
T = np.c_[np.roll(X, -1) - np.roll(X, 1), np.roll(Y, -1) - np.roll(Y, 1)]; nT = np.hypot(*T.T); okT = nT > 1e-9
Tu = T[okT]/nT[okT][:, None]; Q = np.c_[X, Y][okT]; foot = Q - np.sum(Q*Tu, 1)[:, None]*Tu
dped = float(np.max(np.abs((foot[:, 0]/a)**2 + (foot[:, 1]/b)**2 - 1)))
check(1, "forms", dform < 1e-14 and denv < 1e-12 and dped < 1e-6,
      f"MathWorld's x- and y-forms agree to {dform:.0e}; envelope of P.X = |P|^2 matches to {denv:.0e}; pedal of the curve about O lands on the ellipse to {dped:.0e}")

# 2. cusps and nodes
def crossings(Xc, Yc):
    A_ = np.c_[Xc, Yc]; B_ = np.roll(A_, -1, 0); n = len(A_); hits = []
    for i in range(n):
        p, r = A_[i], B_[i] - A_[i]
        q = A_[i + 2:n - (1 if i == 0 else 0)]; sv = B_[i + 2:n - (1 if i == 0 else 0)] - q
        if len(q) == 0: continue
        den = r[0]*sv[:, 1] - r[1]*sv[:, 0]; ok = np.abs(den) > 1e-15
        qp = q - p
        u = np.where(ok, (qp[:, 0]*sv[:, 1] - qp[:, 1]*sv[:, 0])/np.where(ok, den, 1), -1)
        v = np.where(ok, (qp[:, 0]*r[1] - qp[:, 1]*r[0])/np.where(ok, den, 1), -1)
        for j in np.where((u >= 0) & (u < 1) & (v >= 0) & (v < 1))[0]: hits.append(p + u[j]*r)
    return hits
tc = np.linspace(0, 2*math.pi, 3001)[:-1]
hits = crossings(*talbot(a, b, tc)); hits2 = crossings(*talbot(1.0, 0.8, tc))   # e^2 = 0.36 < 1/2
def ncusps(aa, bb):
    Xc, Yc = talbot(aa, bb, t); sp = np.hypot(*np.gradient(np.c_[Xc, Yc], t[1] - t[0], axis=0).T)
    return sum(1 for i in range(len(sp)) if sp[i] < sp[i - 1] and sp[i] <= sp[(i + 1) % len(sp)] and sp[i] < 1e-3)
nc1, nc2 = ncusps(a, b), ncusps(1.0, 0.8)
check(2, "cusps and nodes", nc1 == 4 and nc2 == 0 and len(hits) == 2 and len(hits2) == 0 and all(abs(h[1]) < 1e-3 for h in hits),
      f"e^2 = {e*e:.3f}: {nc1} zero-speed points (cusps), {len(hits)} crossings at "
      + ", ".join(f"({h[0]:.4f}, {h[1]:.0e})" for h in hits) + f"; e^2 = 0.36: {nc2} cusps, {len(hits2)} crossings")

# 3. area and length
A_sh = 0.5*float(np.sum(X*np.roll(Y, -1) - np.roll(X, -1)*Y))
A_mw = (10*a*a*b*b - a**4 - b**4)*math.pi/(8*a*b)
L = float(np.sum(np.hypot(np.diff(np.r_[X, X[0]]), np.diff(np.r_[Y, Y[0]]))))
def K(k):
    x, y = 1.0, math.sqrt(1 - k*k)
    for _ in range(40): x, y = (x + y)/2, math.sqrt(x*y)
    return math.pi/(2*x)
L_mw = 4*b*K(e)
tq = np.linspace(0, 2*math.pi, 2000001)
def fac(bb): c2_ = 1 - bb*bb; return (1 + bb*bb - 3*c2_*np.cos(2*tq))*np.sqrt(1 + bb*bb + c2_*np.cos(2*tq))/(2*math.sqrt(2)*bb)
signed = float(np.trapezoid(fac(b), tq)); unsigned = float(np.trapezoid(np.abs(fac(b)), tq))
X8, Y8 = talbot(1.0, 0.8, t); L8 = float(np.sum(np.hypot(np.diff(np.r_[X8, X8[0]]), np.diff(np.r_[Y8, Y8[0]])))); L8mw = 4*0.8*K(0.6)
check(3, "area and length", abs(A_sh - A_mw) < 1e-8 and abs(L8 - L8mw) < 1e-8 and abs(signed - L_mw) < 1e-9 and abs(unsigned - L) < 1e-8 and L - L_mw > 1,
      f"shoelace {A_sh:.10f} vs (10a^2b^2 - a^4 - b^4) pi/(8ab) = {A_mw:.10f}; b/a = 0.8 (no cusps): polyline {L8:.9f} = 4bK(e) {L8mw:.9f}; "
      f"b/a = {b} (cusps): polyline {L:.6f}, 4bK(e) = {L_mw:.6f} equals the signed speed integral {signed:.6f}")

# 4. curvature and tangential angle
tt = np.linspace(0.05, 2*math.pi - 0.05, 2001); tt = tt[np.min(np.abs(((tt[:, None] - np.array([i*math.pi/2 for i in range(4)])[None]) + math.pi) % (2*math.pi) - math.pi), 1) > 0.05]
h = 1e-3                                                           # five-point stencils
V = [np.array(talbot(a, b, tt + k*h)) for k in (-2, -1, 0, 1, 2)]
d1 = (V[0] - 8*V[1] + 8*V[3] - V[4])/(12*h); d2 = (-V[0] + 16*V[1] - 30*V[2] + 16*V[3] - V[4])/(12*h*h)
dx, dy = d1; ddx, ddy = d2
kap = (dx*ddy - dy*ddx)/np.hypot(dx, dy)**3
kap_mw = 4*math.sqrt(2)*a*a*b*b/((a*a + b*b + c*c*np.cos(2*tt))**1.5*(a*a + b*b - 3*c*c*np.cos(2*tt)))
sp_ = np.hypot(dx, dy); ok4 = sp_ > 1e-2
dk = float(np.max(np.abs(np.abs(kap[ok4]) - np.abs(kap_mw[ok4]))/np.maximum(1, np.abs(kap_mw[ok4]))))
cusp_zone = (a*a + b*b - 3*c*c*np.cos(2*tt)) < 0                 # between a pair of cusps
sgn_same = np.mean(np.sign(kap[ok4]) == np.sign(kap_mw[ok4])); flipped = np.all(np.sign(kap[ok4]) != np.sign(kap_mw[ok4])) == False
ang = np.arctan2(dy, dx); phi = np.arctan(b*np.tan(tt)/a)
dphi = float(np.max(np.abs(((ang - phi) + math.pi/2) % math.pi - math.pi/2)))
dperp = float(np.max(np.abs((ang - phi - math.pi/2 + math.pi/2) % math.pi - math.pi/2)))
agree_in = np.all(np.sign(kap[ok4 & ~cusp_zone]) == np.sign(kap_mw[ok4 & ~cusp_zone])); agree_out = np.all(np.sign(kap[ok4 & cusp_zone]) != np.sign(kap_mw[ok4 & cusp_zone]))
check(4, "curvature and angle", dk < 1e-5 and agree_in and agree_out and dperp < 1e-6 and dphi > 1.5,
      f"|kappa| matches finite differences to {dk:.0e} relative; signs agree off the cusp arcs and are opposite on the arcs between cusps ({np.sum(ok4 & cusp_zone)} samples); "
      f"tangent minus atan(b tan t/a) is pi/2 mod pi to {dperp:.0e}, so that angle is the normal's")

# 5. equidistance: half the curve between the nodes
th = np.linspace(0, 2*math.pi, 20001)[:-1]; ell = np.c_[a*np.cos(th), b*np.sin(th)]
tn = math.asin(math.sqrt((2*c*c - a*a)/(c*c)))                  # y = 0 on the curve: sin^2 t = (2c^2 - a^2)/c^2
sel = np.linspace(tn + 0.02, math.pi - tn - 0.02, 401)
hx, hy = talbot(a, b, sel); H = np.c_[hx, hy]/2
dist_e = np.min(np.hypot(H[:, None, 0] - ell[None, :, 0], H[:, None, 1] - ell[None, :, 1]), 1)
deq = float(np.max(np.abs(np.hypot(*H.T) - dist_e)))
out = np.linspace(-tn + 0.05, tn - 0.05, 50); ox, oy = talbot(a, b, out); O = np.c_[ox, oy]/2
dout = np.min(np.hypot(O[:, None, 0] - ell[None, :, 0], O[:, None, 1] - ell[None, :, 1]), 1)
gap = float(np.min(np.hypot(*O.T) - dout))
check(5, "equidistance", deq < 1e-6 and gap > 1e-3,
      f"half the curve for t in ({tn:.4f}, pi - {tn:.4f}) (node to node) is as far from O as from the ellipse to {deq:.0e}; on the loops beyond the nodes the ellipse is closer by at least {gap:.3f}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp2 in ax.spines.values(): sp2.set_color("#3a3f47")
ax = axs[0]
ax.plot(a*np.cos(th), b*np.sin(th), color="#4ecdc4", lw=1.5, label="ellipse")
for j in range(0, len(t), 8000):
    p = P[j]; d = np.array([-p[1], p[0]])/np.hypot(*p)
    ax.plot([p[0] - 2*d[0], p[0] + 2*d[0]], [p[1] - 2*d[1], p[1] + 2*d[1]], color="#3a3f47", lw=0.5)
ax.plot(X, Y, color="#f5a623", lw=2, label="negative pedal (Talbot)")
for hh in hits: ax.plot(*hh, "o", color="#ef5350", ms=6)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper right")
ax.set_xlim(-1.6, 1.6); ax.set_ylim(-1.3, 1.3); ax.set_title(f"lines through P perpendicular to OP, e^2 = {e*e:.2f}", color="#e6e6e6", fontsize=10)
ax = axs[1]
for bb, col in ((0.9, "#4ecdc4"), (0.75, "#c792ea"), (0.55, "#f5a623"), (0.35, "#ef5350")):
    xx, yy = talbot(1.0, bb, th); ax.plot(xx, yy, color=col, lw=1.4, label=f"b/a = {bb}, e^2 = {1 - bb*bb:.2f}")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper right")
ax.set_xlim(-1.4, 1.4); ax.set_ylim(-1.2, 1.2); ax.set_title("cusps and nodes appear once e^2 > 1/2", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.plot(a*np.cos(th), b*np.sin(th), color="#4ecdc4", lw=1.5)
hx2, hy2 = talbot(a, b, th); ax.plot(hx2/2, hy2/2, color="#3a3f47", lw=1)
ax.plot(H[:, 0], H[:, 1], color="#f5a623", lw=2.2); ax.plot(H[:, 0], -H[:, 1], color="#f5a623", lw=2.2)
for j in range(0, len(H), 80):
    q = H[j]; k = np.argmin(np.hypot(*(ell - q).T)); r_ = np.hypot(*q)
    ax.add_patch(plt.Circle(q, r_, fill=False, color="#c792ea", lw=0.6)); ax.plot([q[0], ell[k, 0]], [q[1], ell[k, 1]], color="#ef5350", lw=0.6)
ax.plot(0, 0, "o", color="#e6e6e6", ms=4)
ax.set_xlim(-1.2, 1.2); ax.set_ylim(-0.9, 0.9); ax.set_title("half curve: as far from O as from the ellipse", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
