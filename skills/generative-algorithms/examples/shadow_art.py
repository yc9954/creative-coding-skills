"""Shadow art: one voxel sculpture that casts three different letters as shadows (after Mitra and Pauly,
Shadow Art, SIGGRAPH Asia 2009).

The user gives the shadows they want as binary images with their projection directions; the sculpture is a
3D shadow volume whose projections should match them. Several shadow images often contradict each other,
and the paper resolves that by an optimisation that warps the inputs towards a consistent state, then lets
the user edit the hull while the shadows stay fixed.

Our version (own code, much simpler than the paper): three orthographic shadows along x, y and z. The
largest volume that casts no unwanted shadow is the intersection of the three extruded silhouettes (the
visual hull). Where the targets disagree, the hull's shadows lose pixels; instead of the paper's warp we
search small shifts and scales of each target for the most consistent set. Then we carve: remove voxels in
random order whenever all three of their rays still hit another voxel, so the shadows stay exactly the same
while the sculpture gets lighter.

Run: python3 shadow_art.py --out shadow_art.png      (numpy + opencv + matplotlib, about 20 s)
"""
import argparse, itertools, sys, time
import numpy as np
import cv2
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
ap.add_argument("--out", default="shadow_art.png")
args = ap.parse_args()

N = 40


def letter(ch, shift=(0, 0), scale=1.0):
    img = np.zeros((N * 4, N * 4), np.uint8)
    size = 4.2 * scale
    (w, h), base = cv2.getTextSize(ch, cv2.FONT_HERSHEY_DUPLEX, size, int(12 * scale))
    org = ((N * 4 - w) // 2 + 4 * shift[1], (N * 4 + h) // 2 + 4 * shift[0])
    cv2.putText(img, ch, org, cv2.FONT_HERSHEY_DUPLEX, size, 255, int(12 * scale), cv2.LINE_AA)
    return cv2.resize(img, (N, N), interpolation=cv2.INTER_AREA) > 100


def hull(sx, sy, sz):
    """V[x, y, z] with shadows: along x -> sx[y, z], along y -> sy[x, z], along z -> sz[x, y]."""
    return sx[None, :, :] & sy[:, None, :] & sz[:, :, None]


def shadows(V):
    return V.any(0), V.any(1), V.any(2)


def missing(V, targets):
    proj = shadows(V)
    return sum(int((t & ~p).sum()) for t, p in zip(targets, proj)), sum(int(t.sum()) for t in targets)

# [1, 2] a consistent case: shadows of a real object come back exactly
x, y, z = np.mgrid[0:N, 0:N, 0:N]
obj = ((x - 20) ** 2 + (y - 18) ** 2 + (z - 22) ** 2 < 120) | ((abs(x - 12) < 6) & (abs(y - 26) < 8) & (abs(z - 12) < 5))
t_obj = shadows(obj)
H_obj = hull(t_obj[0], t_obj[1], t_obj[2])
ok_eq = all(np.array_equal(a, b) for a, b in zip(shadows(H_obj), t_obj))
check(1, "consistent shadows come back exactly", ok_eq and (H_obj >= obj).all(),
      f"shadows of a ball and a box: the hull casts them exactly and contains the object ({obj.sum()} of {H_obj.sum()} voxels)")

targets = (letter("A"), letter("B"), letter("C"))
H0 = hull(*targets)
extra = sum(int((p & ~t).sum()) for p, t in zip(shadows(H0), targets))
check(2, "the hull never casts an unwanted shadow", extra == 0,
      f"{extra} shadow pixels fall outside the targets A, B, C")

# [3] letters contradict each other
m0, tot = missing(H0, targets)
check(3, "three letters contradict each other at first", m0 > 0,
      f"the hull of A, B and C loses {m0} of {tot} target shadow pixels ({m0 / tot:.1%})")

# [4] shift and scale the targets towards consistency
best = (m0, (0, 0, 0, 0, 0, 0), 1.0)
for dA, dB, dC in itertools.product(range(-2, 3), repeat=3):
    for sc in (0.9, 1.0):
        tg = (letter("A", (dA, 0), sc), letter("B", (dB, 0), sc), letter("C", (0, dC), sc))
        mm, tt = missing(hull(*tg), tg)
        if mm / tt < best[0] / tot:
            best = (mm, (dA, dB, dC), sc, tg, tt)
m1, shift, sc, targets2, tot2 = best if len(best) == 5 else (m0, (0, 0, 0), 1.0, targets, tot)
H = hull(*targets2)
check(4, "shifting and scaling the targets removes most contradictions", m1 / tot2 < 0.5 * m0 / tot,
      f"best shifts {shift}, scale {sc}: lost shadow falls from {m0 / tot:.1%} to {m1 / tot2:.1%}")

# [5, 6] carve while keeping the shadows
rng = np.random.default_rng(3)
V = H.copy()
cx, cy, cz = V.sum(0), V.sum(1), V.sum(2)          # voxels on each ray
idx = np.argwhere(V)
rng.shuffle(idx)
for i, j, k in idx:
    if cx[j, k] > 1 and cy[i, k] > 1 and cz[i, j] > 1:
        V[i, j, k] = False
        cx[j, k] -= 1; cy[i, k] -= 1; cz[i, j] -= 1
same = all(np.array_equal(a, b) for a, b in zip(shadows(V), shadows(H)))
check(5, "carving keeps every shadow pixel", same,
      "after carving, all three shadows equal the hull's shadows pixel for pixel")
check(6, "carving makes the sculpture much lighter", V.sum() < 0.4 * H.sum(),
      f"{H.sum()} voxels in the hull, {V.sum()} after carving ({V.sum() / H.sum():.0%})")

# [7] connectedness: the hull holds together, the carved set may not
def components(M):
    n = 0
    seen = np.zeros_like(M)
    for p in np.argwhere(M):
        if seen[tuple(p)]:
            continue
        n += 1
        stack = [tuple(p)]
        seen[tuple(p)] = True
        while stack:
            a, b, c = stack.pop()
            for da, db, dc in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (a + da, b + db, c + dc)
                if 0 <= q[0] < N and 0 <= q[1] < N and 0 <= q[2] < N and M[q] and not seen[q]:
                    seen[q] = True
                    stack.append(q)
    return n
nh, nv = components(H), components(V)
check(7, "the hull holds together; carving down to the minimum breaks it apart", nv > nh,
      f"face-connected pieces: {nh} in the hull, {nv} after carving (why the paper limits edits to keep the "
      f"sculpture buildable)")

# [8] the hull is the largest such volume
outside = np.argwhere(~H)
pick = outside[rng.choice(len(outside), 2000, replace=False)]
viol = sum(1 for i, j, k in pick if not (targets2[0][j, k] and targets2[1][i, k] and targets2[2][i, j]))
check(8, "no voxel can be added without a wrong shadow", viol == 2000,
      f"each of 2000 random voxels outside the hull would cast at least one pixel outside a target")

# render: isometric voxels with three shadow walls
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.25, 0.02, 0.5, 0.96], projection="3d"); ax.set_facecolor("#efe9dd")
small = H[::2, ::2, ::2]
ax.voxels(small, facecolors="#c98c4a", edgecolors="#8a5a2b", linewidth=0.2)
S2 = N // 2
for (img, kind) in ((shadows(small)[0], "x"), (shadows(small)[1], "y"), (shadows(small)[2], "z")):
    ys, zs = np.nonzero(img)
    if kind == "x":
        ax.scatter(np.full(len(ys), -1), ys + 0.5, zs + 0.5, c="#333", s=34, marker="s", alpha=0.75)
    elif kind == "y":
        ax.scatter(ys + 0.5, np.full(len(ys), S2 + 1), zs + 0.5, c="#333", s=34, marker="s", alpha=0.75)
    else:
        ax.scatter(ys + 0.5, zs + 0.5, np.full(len(ys), -1), c="#333", s=34, marker="s", alpha=0.75)
ax.set_xlim(-1, S2 + 1); ax.set_ylim(-1, S2 + 1); ax.set_zlim(-1, S2 + 1)
ax.set_box_aspect((1, 1, 1)); ax.view_init(22, -50); ax.set_axis_off()
ax.set_title("one sculpture, three shadows (hull, every 2nd voxel)", fontsize=11)
proj = shadows(H)
for k, (t, p, name) in enumerate(zip(targets2, proj, "ABC")):
    a = fig.add_axes([0.02, 0.68 - k * 0.31, 0.1, 0.26]); a.imshow(t, cmap="Greys"); a.axis("off")
    a.set_title(f"wanted: {name}", fontsize=9)
    a = fig.add_axes([0.13, 0.68 - k * 0.31, 0.1, 0.26])
    show = np.zeros(t.shape + (3,)); show[p] = (0.2, 0.2, 0.2); show[t & ~p] = (0.85, 0.2, 0.2); show[~t & ~p] = 1
    a.imshow(show); a.axis("off"); a.set_title("cast (red: lost)", fontsize=9)
a = fig.add_axes([0.78, 0.55, 0.2, 0.38])
a.bar(["hull", "carved"], [H.sum(), V.sum()], color=["#c98c4a", "#8a5a2b"]); a.set_ylabel("voxels"); a.set_facecolor("#efe9dd")
a.set_title("same shadows, fewer voxels", fontsize=10)
a = fig.add_axes([0.78, 0.1, 0.2, 0.33])
a.bar(["as drawn", "shifted"], [m0 / tot * 100, m1 / tot2 * 100], color="#7a1f1f"); a.set_ylabel("lost shadow (%)")
a.set_facecolor("#efe9dd"); a.set_title("contradictions between the letters", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
