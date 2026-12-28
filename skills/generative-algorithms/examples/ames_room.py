"""Ames room: a lopsided room built so the peephole sees an ordinary rectangular one.

Source read: Wikipedia, Ames room (seen through a peephole with one eye the room looks like a rectangular box; the
real shape is an irregular hexahedron with one corner farther from the observer; perspective makes the retinal image
match a normal room; an adult in the near corner looks like a giant and in the far corner like a dwarf; Ames's
original had a groove where a ball appears to roll uphill; patent filed 1940, granted 1944; used for forced
perspective in films).

Our construction: put the eye at the origin and apply a perspective collineation P' = P / (1 + w.P) to a rectangular
room. It keeps every point on its own ray from the eye, so the peephole image cannot change, and it maps planes to
planes, so every wall stays flat. w is chosen to leave the right back corner where it is and push the left back
corner k times farther along its ray. Room size, k and the people are ours. Texture is painted to the illusory
geometry, as the source says real rooms are. Lighting and the viewer's perception are not modelled; what we measure
is image geometry.
Run: python ames_room.py --out ames_room.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="ames_room.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

# reference room in eye coordinates (metres): x right, y up, z forward; eye 1.6 m above the floor
X0, X1, Y0, Y1, Z0, Z1 = -2.0, 2.0, -1.6, 1.4, 1.0, 6.0
corners = {f"{a}{b}{c}": np.array([x, y, z]) for a, x in (("L", X0), ("R", X1)) for b, y in (("b", Y0), ("t", Y1)) for c, z in (("f", Z0), ("k", Z1))}
FACES = {"floor": ["Lbf", "Rbf", "Rbk", "Lbk"], "ceiling": ["Ltf", "Rtf", "Rtk", "Ltk"], "back": ["Lbk", "Rbk", "Rtk", "Ltk"],
         "left": ["Lbf", "Lbk", "Ltk", "Ltf"], "right": ["Rbf", "Rbk", "Rtk", "Rtf"]}
K = 1.8
# w with w.(right back corners) = 0 and 1 / (1 + w.left back) = K; w has no y part so verticals stay vertical
RB, LB = np.array([X1, 0, Z1]), np.array([X0, 0, Z1])
A_ = np.array([[RB[0], RB[2]], [LB[0], LB[2]]]); wx, wz = np.linalg.solve(A_, [0.0, 1 / K - 1]); W = np.array([wx, 0.0, wz])
def collineate(P): return P / (1 + P @ W)[..., None]
ames = {k: collineate(v) for k, v in corners.items()}
naive = {k: v * (K if k[0] == "L" and k[2] == "k" else 1.0) for k, v in corners.items()}     # slide only the corner points

def planarity(c, face):
    P = np.array([c[n] for n in face]); P0 = P.mean(0); nrm = np.linalg.svd(P - P0)[2][-1]
    return float(np.abs((P - P0) @ nrm).max())

# 1. rays and flatness
ray_dev = max(np.linalg.norm(np.cross(ames[k], corners[k])) / (np.linalg.norm(ames[k]) * np.linalg.norm(corners[k])) for k in corners)
flat_c = {f: planarity(ames, v) for f, v in FACES.items()}; flat_n = {f: planarity(naive, v) for f, v in FACES.items()}
check(1, "a perspective collineation keeps every corner on its ray from the eye and every wall flat; pushing only the far corner back along its ray bends the floor and ceiling",
      ray_dev < 1e-12 and max(flat_c.values()) < 1e-9 and flat_n["floor"] > 0.05,
      f"largest angle off its ray {ray_dev:.1e}; wall flatness error with the collineation {max(flat_c.values()):.1e} m, with corner sliding: floor {flat_n['floor']:.3f} m, ceiling {flat_n['ceiling']:.3f} m; "
      f"far left corner now {np.linalg.norm(ames['Lbk']) / np.linalg.norm(corners['Lbk']):.2f} x farther")

# ray caster: room faces as planes; texture is the checker of the matching point in the reference room
def plane(c, face):
    P = np.array([c[n] for n in face]); nrm = np.cross(P[1] - P[0], P[2] - P[0]); nrm /= np.linalg.norm(nrm); return P, nrm
def to_reference(Pp):
    """Inverse collineation: the reference-room point on the same ray."""
    return Pp / (1 - Pp @ W)[..., None]
def render(cset, eye, look=np.array([0, 0, 1.0]), n=260, f=0.9, illusory=True):
    ys, xs = np.mgrid[0:n, 0:n]; u = (xs - n / 2) / (n / 2) * f; v = -(ys - n / 2) / (n / 2) * f
    zf = look / np.linalg.norm(look); xf = np.cross([0, 1, 0], zf); xf /= np.linalg.norm(xf); yf = np.cross(zf, xf)
    d = u[..., None] * xf + v[..., None] * yf + zf; d = d.reshape(-1, 3)
    tbest = np.full(len(d), np.inf); hit = np.zeros((len(d), 3)); fid = np.full(len(d), -1)
    for i, (nm, face) in enumerate(FACES.items()):
        P, nrm = plane(cset, face)
        den = d @ nrm; ok = np.abs(den) > 1e-9
        t = np.where(ok, ((P[0] - eye) @ nrm) / np.where(ok, den, 1), 1e9)
        X = eye + t[:, None] * d
        # inside the quad: same side of all four edges
        inside = np.ones(len(d), bool)
        for a in range(4):
            e = P[(a + 1) % 4] - P[a]; inside &= (np.cross(e, X - P[a]) @ nrm) >= -1e-9
        sel = (t > 1e-6) & inside & (t < tbest)
        tbest[sel] = t[sel]; hit[sel] = X[sel]; fid[sel] = i
    ref = to_reference(hit) if illusory else hit
    q = (ref + 0.0137) * 2                     # offset keeps checker edges off the room's exact half-metre corners
    chk = ((np.floor(q[:, 0]) + np.floor(q[:, 1]) + np.floor(q[:, 2])) % 2)
    shade = np.array([0.95, 0.75, 0.55, 0.85, 0.65])[np.clip(fid, 0, 4)]
    img = np.where(fid >= 0, shade * (0.55 + 0.45 * chk), 0.1)
    return img.reshape(n, n), ref.reshape(n, n, 3), fid.reshape(n, n)

# 2. through the peephole the two rooms give the same picture; from 0.6 m to the side they don't
eye0 = np.zeros(3); eye1 = np.array([0.6, 0.0, 0.0])
im_ref, _, _ = render(corners, eye0, illusory=False); im_ames, _, _ = render(ames, eye0)
look1 = np.array([-0.6, 0, 3.5])
im_ref1, _, _ = render(corners, eye1, look1, illusory=False); im_ames1, _, _ = render(ames, eye1, look1)
d0 = float(np.abs(im_ref - im_ames).mean()); d1 = float(np.abs(im_ref1 - im_ames1).mean())
check(2, "through the peephole the lopsided room renders the same picture as the rectangular one; from 0.6 m to the side the pictures differ",
      d0 < 0.01 and d1 > 0.05, f"mean pixel difference at the peephole {d0:.4f}, from 0.6 m aside {d1:.3f}")

# 3. two equal people in the back corners: angular heights differ by the depth ratio
def person_height_angle(c_floor, h=1.7):
    feet = c_floor; head = feet + np.array([0, h, 0])
    a = lambda P: np.arctan2(P[1], P[2])
    return a(head) - a(feet)
inset = 0.4
pl = collineate(np.array([X0 + inset, Y0, Z1 - inset])); pr = collineate(np.array([X1 - inset, Y0, Z1 - inset]))
al, ar = person_height_angle(pl), person_height_angle(pr)
check(3, "two people of the same height in the far and near back corners subtend angles in the ratio of their distances, so the near one looks like a giant",
      abs((ar / al) / (pl[2] / pr[2]) - 1) < 0.08 and ar / al > 1.5,
      f"near corner {np.degrees(ar):.1f} deg, far corner {np.degrees(al):.1f} deg, ratio {ar / al:.2f}; depth ratio {pl[2] / pr[2]:.2f}")

# 4. the floor really slopes down toward the far corner while the peephole sees it level
drop = float(corners["Lbk"][1] - ames["Lbk"][1])
check(4, "the real floor drops toward the far corner, so a ball there rolls away from the viewer while the peephole shows a level floor (Gregory's uphill groove)",
      drop > 0.3, f"far left floor corner sits {drop:.2f} m below the near right one; its picture is the same level floor point")

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
for i, (im, tt) in enumerate(((im_ref, "rectangular room, peephole"), (im_ames, "Ames room, peephole"), (im_ames1, "Ames room, 0.6 m to the side"))):
    ax = fig.add_axes([0.01 + i * 0.2, 0.45, 0.19, 0.5]); ax.imshow(im, cmap="copper", vmin=0, vmax=1); ax.axis("off"); ax.set_title(tt, fontsize=9)
    if i < 2:
        for P, c in ((pl, "#2b6cb0"), (pr, "#c53030")):
            fpx = lambda Q: (Q[0] / Q[2] / 0.9 * 130 + 130, -Q[1] / Q[2] / 0.9 * 130 + 130)
            Q = (collineate(np.array([X0 + inset, Y0, Z1 - inset])) if c == "#2b6cb0" else collineate(np.array([X1 - inset, Y0, Z1 - inset]))) if i == 1 else (np.array([X0 + inset, Y0, Z1 - inset]) if c == "#2b6cb0" else np.array([X1 - inset, Y0, Z1 - inset]))
            a0, a1 = fpx(Q), fpx(Q + np.array([0, 1.7, 0]))
            ax.plot([a0[0], a1[0]], [a0[1], a1[1]], color=c, lw=4, solid_capstyle="round")
ax = fig.add_axes([0.63, 0.45, 0.35, 0.5])
for cset, col, lab in ((corners, "0.5", "rectangular"), (ames, "#c05621", "Ames (collineation)")):
    q = np.array([cset[n] for n in ["Lbf", "Rbf", "Rbk", "Lbk", "Lbf"]]); ax.plot(q[:, 0], q[:, 2], color=col, lw=2, label=lab)
for nm in ("Lbk", "Rbk"):
    ax.plot([0, ames[nm][0] * 1.05], [0, ames[nm][2] * 1.05], ":", color="0.6", lw=0.8)
ax.plot(0, 0, "ko"); ax.text(0.1, 0.1, "peephole", fontsize=8)
ax.plot(pl[0], pl[2], "o", color="#2b6cb0"); ax.plot(pr[0], pr[2], "o", color="#c53030")
ax.set_aspect("equal"); ax.legend(fontsize=7, loc="lower right"); ax.set_title("plan view: same rays, different room", fontsize=9); ax.set_xlabel("x (m)", fontsize=8); ax.set_ylabel("depth (m)", fontsize=8)
ax = fig.add_axes([0.06, 0.07, 0.4, 0.3])
ax.bar(["near corner", "far corner"], [np.degrees(ar), np.degrees(al)], color=["#c53030", "#2b6cb0"]); ax.set_ylabel("angular height (deg)", fontsize=8)
ax.set_title(f"same 1.7 m person: {ar / al:.2f}x apparent size", fontsize=9)
ax = fig.add_axes([0.55, 0.07, 0.4, 0.3])
ax.bar(list(flat_n.keys()), list(flat_n.values()), color="#999", label="slide corners only"); ax.bar(list(flat_c.keys()), list(flat_c.values()), color="#c05621", label="collineation")
ax.set_ylabel("worst corner off the wall plane (m)", fontsize=8); ax.legend(fontsize=7); ax.set_title("flat walls need the collineation", fontsize=9); ax.tick_params(labelsize=7)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
