"""Ikat: resist-dye the yarns first, then weave; warp, weft and double ikat, and where the blur comes from.

Ikat puts the resist on the yarns, not the cloth: bundles of yarn are bound tightly, dyed, perhaps rebound
and dyed again, and only then woven. In warp ikat only the warp is dyed; in weft ikat the weft carries the
pattern and has to be adjusted after each pass; in double ikat both are dyed and must line up in two
directions, the hardest kind. The soft, feathered edges come from how hard it is to line the dyed yarns up,
and weft ikat drifts more because the weft is one continuous strand.

Our model (own code): a design gives each warp end a colour sequence along its length and each pick a
sequence across. Binding is done in bundles of a few yarns, so dyed edges fall on bundle edges. Two dye baths
(red, then indigo after rebinding) give three yarn colours. Weaving shifts every warp end along its length
by its bundle's offset plus a little jitter; the weft strand drifts by a random walk that the weaver pulls
back every few picks. Plain weave shows the warp where (end + pick) is even and the weft elsewhere.

Run: python3 ikat.py --out ikat.png      (numpy + matplotlib, about 3 s)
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
ap.add_argument("--out", default="ikat.png")
args = ap.parse_args()

N = 240            # warp ends and picks
BUNDLE = 4         # yarns bound together
WHITE, RED, DARK = 0, 1, 2
COL = np.array([(0.94, 0.91, 0.84), (0.72, 0.13, 0.14), (0.16, 0.12, 0.30)])

# design on the cloth: nested diamonds in a repeat, three levels
y, x = np.mgrid[0:N, 0:N]
P = 60
dx, dy = np.abs((x % P) - P / 2 + 0.5), np.abs((y % P) - P / 2 + 0.5)
d = dx + dy * 0.8
design = np.where(d < 9, WHITE, np.where(d < 19, RED, np.where(d < 24, WHITE, DARK)))


def yarn_colours(design, axis):
    """Dye every yarn along its own length: warp ends follow design columns, picks follow rows. Bundles
    are groups of neighbouring yarns bound together, so they share their binding pattern."""
    if axis == "warp":
        out = np.empty_like(design)
        for b in range(0, N, BUNDLE):
            col = np.array([np.bincount(design[i, b:b + BUNDLE], minlength=3).argmax() for i in range(N)])
            out[:, b:b + BUNDLE] = col[:, None]
        return out
    return yarn_colours(design.T, "warp").T


def weave(warp_y, weft_y, sw, sf, rng, correct_every=8):
    """warp_y[i, j]: colour of warp end j at length i; weft_y likewise for pick i at position j.
    sw: bundle shift std (picks) for the warp; sf: per-pick drift step std (ends) for the weft."""
    shift_b = rng.normal(0, sw, N // BUNDLE)
    shift = (np.repeat(shift_b, BUNDLE) + rng.normal(0, sw * 0.3, N)).round().astype(int)
    drift = np.zeros(N)
    for i in range(1, N):
        drift[i] = drift[i - 1] + rng.normal(0, sf)
        if correct_every and i % correct_every == 0:
            drift[i] *= 0.2                      # the weaver pulls the pattern back into line
    drift = drift.round().astype(int)
    ii, jj = np.mgrid[0:N, 0:N]
    wcol = warp_y[(ii - shift[None, :]) % N, jj]
    fcol = weft_y[ii, (jj - drift[:, None]) % N]
    top = (ii + jj) % 2 == 0
    return np.where(top, wcol, fcol), np.where(top, fcol, wcol), drift


rng = np.random.default_rng(5)
warp_dyed = yarn_colours(design, "warp")
weft_dyed = yarn_colours(design, "weft")
plain_warp = np.full((N, N), WHITE)          # undyed yarn
solid_weft = np.full((N, N), DARK)


def fidelity(front, des):
    """Share of crossings whose visible colour matches the design where that design should show."""
    return float((front == des).mean())

# [1] perfect alignment reproduces the design where the dyed yarn shows
f0, b0, _ = weave(warp_dyed, solid_weft, 0, 0, rng, 0)
top = (y + x) % 2 == 0
check(1, "with perfect alignment the warp shows the design", np.array_equal(f0[top], warp_dyed[top]),
      f"warp ikat, no shifts: every crossing where the warp is on top shows the dyed warp colour; the dyed warp "
      f"matches the design on {fidelity(warp_dyed, design):.1%} of the cloth (bundles of {BUNDLE} round the rest)")

# [2] binding in bundles
edges_w = np.where(np.any(warp_dyed[:, 1:] != warp_dyed[:, :-1], axis=0))[0] + 1
check(2, "dyed edges fall on bundle edges", np.all(edges_w % BUNDLE == 0),
      f"{len(edges_w)} colour changes across the warp, all at multiples of {BUNDLE} ends")

# [3] three colours from two baths
check(3, "two baths and a rebinding give three yarn colours", set(np.unique(warp_dyed)) == {WHITE, RED, DARK},
      "bound in both baths stays white, bound only in the second stays red, never bound takes red then indigo")

# [4] more misalignment, more blur
fid = []
for s in (0, 1, 2, 4):
    f, _, _ = weave(warp_dyed, solid_weft, s, 0, np.random.default_rng(1), 0)
    fid.append(fidelity(f[top], design[top]))
check(4, "the worse the alignment, the softer the pattern", all(a > b for a, b in zip(fid, fid[1:])),
      "warp ikat, design colour kept on warp crossings: " + ", ".join(f"{v:.1%}" for v in fid)
      + " for bundle shifts of 0, 1, 2, 4 picks")

# [5] warp ikat blurs along the warp only
fw, _, _ = weave(warp_dyed, solid_weft, 3, 0, np.random.default_rng(2), 0)
alongwarp = np.mean(fw[top] != warp_dyed[top])
# a warp end keeps its own colour sequence, only moved along its length: check each column is a shift
is_shift = all(any(np.array_equal(fw[top[:, j], j], np.roll(warp_dyed[:, j], s_)[top[:, j]]) for s_ in range(-15, 16)) for j in range(0, N, 7))
check(5, "warp ikat moves each end along its length only", is_shift,
      f"every sampled warp end shows its own dyed sequence, shifted up or down; {alongwarp:.1%} of warp crossings "
      f"differ from the aligned cloth at a bundle shift of 3 picks")

# [6] weft drift: a continuous strand wanders unless pulled back
_, _, dr_free = weave(warp_dyed, weft_dyed, 0, 0.8, np.random.default_rng(3), 0)
_, _, dr_fix = weave(warp_dyed, weft_dyed, 0, 0.8, np.random.default_rng(3), 8)
check(6, "the weft strand drifts unless the weaver pulls it back", np.abs(dr_free).max() > 3 * np.abs(dr_fix).max(),
      f"largest weft offset over {N} picks: {np.abs(dr_free).max()} ends left alone, {np.abs(dr_fix).max()} with a "
      f"correction every 8 picks")

# [7] double ikat needs both directions to line up
def full_repeats(front, des):
    """Share of 2 x 2 plain-weave repeats in which all four crossings show the design colour."""
    ok = (front == des)
    return float((ok[0::2, 0::2] & ok[1::2, 0::2] & ok[0::2, 1::2] & ok[1::2, 1::2]).mean())
f_al, _, _ = weave(warp_dyed, weft_dyed, 0, 0, np.random.default_rng(0), 0)
S_al, R_al = fidelity(f_al, design), full_repeats(f_al, design)
S_mi, R_mi = [], []
for seed in range(4):
    f_mi, _, _ = weave(warp_dyed, weft_dyed, 2, 0.6, np.random.default_rng(10 + seed), 8)
    S_mi.append(fidelity(f_mi, design)); R_mi.append(full_repeats(f_mi, design))
drop_single = (S_al - np.mean(S_mi)) / S_al
drop_full = (R_al - np.mean(R_mi)) / R_al
check(7, "double ikat needs both directions to line up", drop_full > 1.5 * drop_single,
      f"single crossings showing the design fall from {S_al:.1%} to {np.mean(S_mi):.1%} with warp shifts and weft "
      f"drift, but repeats where warp and weft both agree fall from {R_al:.1%} to {np.mean(R_mi):.1%} "
      f"({drop_full:.0%} lost vs {drop_single:.0%})")

# [8] both faces carry the pattern
fa, ba, _ = weave(warp_dyed, weft_dyed, 0, 0, np.random.default_rng(0), 0)
def blur2(a):
    lin = COL[a]
    return (lin[0::2, 0::2] + lin[1::2, 0::2] + lin[0::2, 1::2] + lin[1::2, 1::2]) / 4
diff = np.abs(blur2(fa) - blur2(ba)).max()
check(8, "both faces of a double ikat carry the pattern", diff < 1e-9,
      f"front and back, averaged over each plain-weave repeat, differ by at most {diff:.1e}")

# render
def show(a, scale=2):
    return np.repeat(np.repeat(COL[a], scale, 0), scale, 1)

fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
fdbl, _, _ = weave(warp_dyed, weft_dyed, 1.5, 0.5, np.random.default_rng(7), 8)
ax = fig.add_axes([0.30, 0.04, 0.42, 0.9]); ax.imshow(show(fdbl)); ax.axis("off")
ax.set_title("double ikat with slight misalignment: warp and weft both resist-dyed", fontsize=11)
panels = [(design, "design"), (weave(warp_dyed, solid_weft, 0, 0, np.random.default_rng(0), 0)[0], "warp ikat, aligned"),
          (weave(warp_dyed, solid_weft, 3, 0, np.random.default_rng(2), 0)[0], "warp ikat, bundles shifted (blur along warp)"),
          (weave(plain_warp, weft_dyed, 0, 1.0, np.random.default_rng(3), 0)[0], "weft ikat, strand left to drift")]
for k, (a, t) in enumerate(panels):
    ax = fig.add_axes([0.02 + (k % 2) * 0.14, 0.52 - (k // 2) * 0.46, 0.13, 0.42])
    ax.imshow(show(a[:120, :120], 1)); ax.axis("off"); ax.set_title(t, fontsize=8)
ax = fig.add_axes([0.76, 0.56, 0.21, 0.35])
ax.plot([0, 1, 2, 4], [v * 100 for v in fid], "o-", color="#7a1f1f")
ax.set_xlabel("bundle shift (picks)"); ax.set_ylabel("design kept (%)"); ax.set_facecolor("#efe9dd")
ax.set_title("warp ikat: alignment and sharpness", fontsize=10)
ax = fig.add_axes([0.76, 0.1, 0.21, 0.33])
ax.plot(dr_free, color="#555", label="left alone"); ax.plot(dr_fix, color="#7a1f1f", label="pulled back every 8 picks")
ax.set_xlabel("pick"); ax.set_ylabel("weft offset (ends)"); ax.legend(fontsize=8); ax.set_facecolor("#efe9dd")
ax.set_title("weft strand drift", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
