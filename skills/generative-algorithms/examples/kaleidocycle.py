"""Kaleidocycle: a ring of tetrahedra hinged on opposite edges that turns
inside out forever.

Our model: each tetrahedron carries two perpendicular opposite edges (the
hinges) at distance a apart; the ring is a closed chain of revolute joints
(Denavit-Hartenberg links with length a, twist +-90 deg, offset 0). Hinge
length L sets the tetrahedron's shape (L = sqrt(2) a is a regular one).

Checks:
 1. twist signs: with the same twist sign on every link, every closed
    six-ring Newton finds is folded (two hinges at 180 deg); alternating the
    sign gives open closed rings, all of the form (p, q, p, q, p, q)
 2. the hexagonal family: closure residual along the whole loop, the curve
    cos p + cos q + cos p cos q = 1 + 2 cos(4 pi / N) (our derivation: the
    two-link rotation must be 720/N deg) also matching the random closures,
    and the rank of the closure Jacobian: 5 all along the symmetric
    family, one short of the 6 a generic ring has, so the null space is
    N - 5 (1 for six tetrahedra, 3 for eight, 5 for ten) where the generic
    count N - 6 would give 0 for six
 3. the page's four sets of six faces: over one loop each tetrahedron's face
    nearest the ring axis direction runs through all four of its faces, and
    tetrahedra 0, 2, 4 always show the same face
 4. proportions: the six-ring turns all the way without overlap only for
    L <= 2a/sqrt(3) (hinge dihedral 60 deg), regular tetrahedra overlap; an
    eight-ring of regular tetrahedra turns freely and leaves a central gap,
    measured as a - L/2
 5. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

NCHECK = 5
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

H = math.pi / 2
def T(th, al, a=1.0):
    c, s = math.cos(th), math.sin(th); ca, sa = math.cos(al), math.sin(al)
    return np.array([[c, -s*ca, s*sa, a*c], [s, c*ca, -c*sa, a*s], [0, sa, ca, 0], [0, 0, 0, 1]])
def frames(th, als):
    W = [np.eye(4)]
    for t, al in zip(th, als): W.append(W[-1] @ T(t, al))
    return W
def res(th, als):
    M = frames(th, als)[-1]; R = M[:3, :3]
    return np.array([R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1], np.trace(R)-3, *M[:3, 3]])
def jac(th, als):
    r = res(th, als)
    return np.array([(res(th + np.eye(len(th))[j]*1e-7, als) - r) / 1e-7 for j in range(len(th))]).T
def newton(th, als, it=60):
    th = th.copy()
    for _ in range(it):
        r = res(th, als)
        if np.linalg.norm(r) < 1e-14: break
        th += np.linalg.lstsq(jac(th, als), -r, rcond=None)[0]
    return th, np.linalg.norm(res(th, als))
def wrap(x): return (x + math.pi) % (2*math.pi) - math.pi
def alt(N): return [H, -H] * (N // 2)
def qN(p, N, s):
    k = 1 + 2*math.cos(4*math.pi/N); c = (k - math.cos(p)) / (1 + math.cos(p))
    return None if abs(c) > 1 else s*math.acos(c)
def loop(N, n):
    a, b = [], []
    for p in np.radians(np.linspace(-179.9, 179.9, n)):
        q = qN(p, N, 1)
        if q is not None: a.append((p, q)); b.append((p, -q))
    return a + b[::-1]
def tets(th, als, L):
    W = frames(th, als)
    return [np.array([(W[i] @ [0, 0, s*L/2, 1])[:3] for s in (1, -1)] +
                     [(W[i+1] @ [0, 0, s*L/2, 1])[:3] for s in (1, -1)]) for i in range(len(th))]
def sep(A, B):  # separating-axis distance; < 0 means the two overlap
    def fn(V): return [np.cross(V[b]-V[a], V[c]-V[a]) for a, b, c in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)]]
    def ed(V): return [V[j]-V[i] for i in range(4) for j in range(i+1, 4)]
    best = -1e9
    for ax in fn(A) + fn(B) + [np.cross(e, f) for e in ed(A) for f in ed(B)]:
        n = np.linalg.norm(ax)
        if n < 1e-9: continue
        a, b = A @ (ax/n), B @ (ax/n)
        best = max(best, b.min()-a.max(), a.min()-b.max())
    return best
def worst_sep(N, L, lp):
    w = 1e9
    for p, q in lp:
        Tt = tets(np.array([p, q]*(N//2)), alt(N), L)
        for i in range(N):
            for j in range(i+1, N): w = min(w, sep(Tt[i], Tt[j]))
    return w
def axis(th, als):
    M = frames(th, als)[2]; R = M[:3, :3]; t = M[:3, 3]
    w, v = np.linalg.eig(R); u = np.real(v[:, np.argmin(abs(w-1))])
    if np.dot(u, [R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1]]) < 0: u = -u
    c = np.linalg.lstsq(np.eye(3)-R, t - np.dot(t, u)*u, rcond=None)[0]
    return u, c
def axis_gap(th, als, L):
    u, c = axis(th, als)
    e1 = np.cross(u, [1, 0, 0]) if abs(u[0]) < .9 else np.cross(u, [0, 1, 0])
    e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1); g = 1e9
    for V in tets(th, als, L):
        P = np.array([[(x-c) @ e1, (x-c) @ e2] for x in V])
        for tri in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)]:
            A, B, C = P[list(tri)]
            cr = [A[0]*B[1]-A[1]*B[0], B[0]*C[1]-B[1]*C[0], C[0]*A[1]-C[1]*A[0]]
            if min(cr) >= 0 or max(cr) <= 0: return 0.0
        for i in range(4):
            for j in range(i+1, 4):
                A, B = P[i], P[j]
                if (B-A) @ (B-A) < 1e-18: continue
                tt = np.clip(-A @ (B-A) / ((B-A) @ (B-A)), 0, 1)
                g = min(g, np.linalg.norm(A + tt*(B-A)))
    return g

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="kaleidocycle.png")
args = ap.parse_args(); t0 = time.time(); rng = np.random.default_rng(7)

# 1. twist sign classes
folded = opened = 0; alt_sols = []
for k in range(40):
    th, r = newton(rng.uniform(-math.pi, math.pi, 6), [H]*6)
    if r < 1e-12:
        d = np.sort(np.abs(np.abs(wrap(th)) - math.pi))
        folded += d[1] < 1e-6
        opened += d[1] >= 1e-6
for k in range(60):
    th, r = newton(rng.uniform(-math.pi, math.pi, 6), alt(6))
    if r < 1e-12: alt_sols.append(wrap(th))
pattern = max(np.max(np.abs(wrap(s[2:] - s[:-2]))) for s in alt_sols)
nonfold = min(np.min(np.abs(np.abs(s) - math.pi)) for s in alt_sols)
check(1, "twist signs", folded > 10 and opened == 0 and len(alt_sols) >= 5 and pattern < 1e-8 and nonfold > 0.01,
      f"same sign: {folded} closed rings, all folded; alternating: {len(alt_sols)} closed rings, "
      f"theta_i = theta_(i+2) to {pattern:.1e}, no hinge nearer 180 deg than {math.degrees(nonfold):.1f} deg")

# 2. the family, its curve and its mobility
rel = lambda p, q: math.cos(p) + math.cos(q) + math.cos(p)*math.cos(q)
relerr = max(abs(rel(s[0], s[1]) - 0.0) for s in alt_sols)
lp6 = loop(6, 241)
cl = max(np.linalg.norm(res(np.array([p, q]*3), alt(6))) for p, q in lp6)
sv6 = np.array([np.linalg.svd(jac(np.array([p, q]*3), alt(6)), compute_uv=False)[[-1, -2]] for p, q in lp6[::4]])
nulls = {}
for N in (8, 10):
    p = math.radians(40); q = qN(p, N, 1)
    s = np.linalg.svd(jac(np.array([p, q]*(N//2)), alt(N)), compute_uv=False)
    nulls[N] = (N - int(np.sum(s > 1e-5)), float(s[s > 1e-5].min()))
    cl = max(cl, np.linalg.norm(res(np.array([p, q]*(N//2)), alt(N))))
prange = math.degrees(max(p for p, q in lp6))
check(2, "family", relerr < 1e-10 and cl < 1e-13 and sv6[:, 0].max() < 1e-5 and sv6[:, 1].min() > 1.0
      and nulls[8][0] == 3 and nulls[10][0] == 5,
      f"random closures on cos p + cos q + cos p cos q = 0 to {relerr:.1e}; closure along the loops {cl:.1e}; "
      f"six: rank 5, null space 1 (smallest nonzero singular value {sv6[:,1].min():.3f}), p within +-{prange:.1f} deg; "
      f"null space eight: {nulls[8][0]}, ten: {nulls[10][0]}")

# 3. four sets of six faces
labels = []
for p, q in lp6:
    th = np.array([p, q]*3); u, c = axis(th, alt(6)); row = []
    for V in tets(th, alt(6), 1.0):
        best, arg = -9, None
        for k in range(4):
            F = np.delete(V, k, axis=0); n = np.cross(F[1]-F[0], F[2]-F[0]); n /= np.linalg.norm(n)
            if n @ (V[k] - F[0]) > 0: n = -n
            if n @ u > best: best, arg = n @ u, k
        row.append(arg)
    labels.append(row)
labels = np.array(labels)
per = [len(set(labels[:, i])) for i in range(6)]
same = bool(np.all(labels[:, 0] == labels[:, 2]) and np.all(labels[:, 0] == labels[:, 4])
            and np.all(labels[:, 1] == labels[:, 3]) and np.all(labels[:, 1] == labels[:, 5]))
changes = int(np.sum(labels[1:, 0] != labels[:-1, 0]))
check(3, "four sets of six faces", per == [4]*6 and same,
      f"distinct top faces per tetrahedron over one loop {per}, tetrahedra 0, 2, 4 (and 1, 3, 5) agree at all "
      f"{len(lp6)} samples, {changes} changes of top face on tetrahedron 0")

# 4. proportions and the central gap
lpc = lp6[::3]
lo, hi = 1.0, math.sqrt(2)
for _ in range(12):
    m = (lo + hi) / 2
    if worst_sep(6, m, lpc) >= -1e-9: lo = m
    else: hi = m
reg6 = worst_sep(6, math.sqrt(2), lpc)
lp8 = loop(8, 61)
gaps = {}
for L in (1.0, math.sqrt(2), 1.8):
    gaps[L] = (min(axis_gap(np.array([p, q]*4), alt(8), L) for p, q in lp8), worst_sep(8, L, lp8[::2]))
gap_ok = all(abs(g - (1 - L/2)) < 1e-6 and s > -1e-9 for L, (g, s) in gaps.items())
dih = math.degrees(2*math.atan(lo/2))
check(4, "proportions", abs(lo - 2/math.sqrt(3)) < 1e-3 and reg6 < -0.1 and gap_ok,
      f"six-ring turns fully up to L/a = {lo:.4f} (2/sqrt3 = {2/math.sqrt(3):.4f}, hinge dihedral {dih:.2f} deg); "
      f"regular tetrahedra overlap by {-reg6:.3f}a; eight-ring gap " +
      ", ".join(f"L={L:.3f}: {g:.4f}" for L, (g, s) in gaps.items()) + " = a - L/2, no overlap")

# 5. render
fig = plt.figure(figsize=(15, 5), facecolor="#101318")
cols = ["#f5a623", "#4ecdc4", "#c792ea", "#ef5350"]
def draw(ax, N, L, p, title):
    th = np.array([p, qN(p, N, 1)]*(N//2)); Tt = tets(th, alt(N), L)
    u, c = axis(th, alt(N))
    e1 = np.cross(u, [1, 0, 0]) if abs(u[0]) < .9 else np.cross(u, [0, 1, 0]); e1 /= np.linalg.norm(e1)
    Rm = np.array([e1, np.cross(u, e1), u])
    polys, fc = [], []
    for V in Tt:
        V = (V - c) @ Rm.T
        for k in range(4):
            polys.append(np.delete(V, k, axis=0)); fc.append(cols[k])
    pc = Poly3DCollection(polys, facecolors=fc, edgecolors="#101318", linewidths=0.6, alpha=0.95)
    ax.add_collection3d(pc); r = 0.55 + 0.45*L + (0.35 if N > 6 else 0)
    ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(-r, r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=50, azim=30); ax.set_axis_off()
    ax.set_facecolor("#101318"); ax.set_title(title, color="#e6e6e6", fontsize=11)
L6 = 2/math.sqrt(3) - 1e-3
draw(fig.add_subplot(1, 3, 1, projection="3d"), 6, L6, math.radians(-90), "six tetrahedra, L = 2a/sqrt3, p = -90 deg")
draw(fig.add_subplot(1, 3, 2, projection="3d"), 6, L6, math.radians(30), "same ring turned, p = 30 deg")
draw(fig.add_subplot(1, 3, 3, projection="3d"), 8, math.sqrt(2), math.radians(0), "eight regular tetrahedra, gap a - L/2")
fig.subplots_adjust(left=0, right=1, bottom=0, top=0.9, wspace=0); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
