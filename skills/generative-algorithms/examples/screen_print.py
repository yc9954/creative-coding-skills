"""Screen printing (serigraphy) simulated: colour separation, photo stencils, registration, trapping, mesh and halftones.

From the Wikipedia article: ink is pushed through the open mesh while a stencil blocks the rest; one colour prints at a
time, so a multi-colour print needs several screens kept in registration; finer mesh suits finer detail; the wet ink
deposit is proportional to the thickness of the mesh and/or stencil; a photo stencil is made by exposing emulsion to UV
through a film and washing away the unexposed parts; CMYK halftones simulate many colours with four screens, with more
translucent inks.

Our version (own code): k-means colour separation into spot screens, stencils from film positives, opaque inks printed
light to dark with per-screen registration errors, trapping (spreading lighter colours under darker ones), a mesh
grid that sets which stencil openings print, translucent CMYK halftones, and a moire measure. Trapping and the moire
measure are standard print practice we model ourselves; the article does not cover them.

Run: python3 screen_print.py --out screen_print.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="screen_print.png")
args = ap.parse_args()
rng = np.random.default_rng(2)
H = W = 240

# a poster: paper, a yellow sun, an orange hill, a teal sea, dark lettering bars
y, x = np.mgrid[0:H, 0:W]
art = np.ones((H, W, 3)) * [0.97, 0.95, 0.9]
art[(x - 160) ** 2 + (y - 70) ** 2 < 45 ** 2] = [0.98, 0.8, 0.15]
art[y > 120 + 30 * np.sin(x / 40)] = [0.9, 0.45, 0.2]
art[y > 180 + 8 * np.sin(x / 15)] = [0.1, 0.5, 0.55]
art[(y > 20) & (y < 34) & (x > 20) & (x < 110)] = [0.12, 0.1, 0.15]
art[(y > 44) & (y < 52) & (x > 20) & (x < 80)] = [0.12, 0.1, 0.15]
art += rng.normal(0, 0.03, art.shape)                      # scan noise

def kmeans(px, k, iters=25):
    c = [px[0]]                                               # farthest-point start: each new centre is the pixel farthest from the others
    for _ in range(k - 1):
        d = np.min(((px[:, None] - np.array(c)[None]) ** 2).sum(2), 1)
        c.append(px[np.argmax(d)])
    c = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((px[:, None] - c[None]) ** 2).sum(2), 1)
        c = np.array([px[lab == j].mean(0) if np.any(lab == j) else c[j] for j in range(k)])
    return c, lab

# [1] separation: 5 clusters (paper + 4 inks), each pixel belongs to exactly one
cent, lab = kmeans(art.reshape(-1, 3), 5)
lab = lab.reshape(H, W)
order = np.argsort(-cent.sum(1))                             # lightest first: paper, then inks light to dark
paper = order[0]; inks = order[1:]
recon = cent[lab]
err = np.sqrt(((recon - np.clip(art, 0, 1)) ** 2).mean())
check(1, "k-means splits the poster into paper and four spot screens that tile the image", len(np.unique(lab)) == 5 and err < 0.05,
      f"RMS error {err:.3f}; ink colours light to dark {np.round(cent[inks], 2).tolist()}")

# [2] photo stencil: film is opaque where ink should go; light hardens emulsion elsewhere; unexposed washes out = open mesh
films = [lab == j for j in inks]                              # film positive per screen (True = opaque)
stencils = []
for f in films:
    exposed = ~f                                              # UV passes clear film
    hardened = exposed
    open_mesh = ~hardened                                     # unexposed emulsion washes away
    stencils.append(open_mesh)
check(2, "each stencil opens exactly where its film positive is opaque", all(np.array_equal(s, f) for s, f in zip(stencils, films)),
      f"open areas {[int(s.sum()) for s in stencils]} pixels")

def shift(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)

def print_opaque(stencils, offsets, trap=0):
    """Print screens light to dark with opaque inks; trap spreads each lighter screen by `trap` px under later ones."""
    out = np.full((H, W), -1)
    for i, (s, (dy, dx)) in enumerate(zip(stencils, offsets)):
        m = s.copy()
        if trap and i < len(stencils) - 1:
            later = np.any(stencils[i + 1:], 0)
            grown = m.copy()
            for ddy in range(-trap, trap + 1):
                for ddx in range(-trap, trap + 1):
                    if ddy * ddy + ddx * ddx <= trap * trap:
                        grown |= shift(m, ddy, ddx)
            m = m | (grown & later)                             # spread only where a darker ink will print on top
        out[shift(m, dy, dx)] = i
    return out

target = np.full((H, W), -1)
for i, s in enumerate(stencils):
    target[s] = i
inner = (slice(6, H - 6), slice(6, W - 6))
near_paper = target < 0
for _ in range(4):                                            # grow the paper by 4 px: edges against paper just shift, trapping cannot help there
    near_paper = near_paper | shift(near_paper, 1, 0) | shift(near_paper, -1, 0) | shift(near_paper, 0, 1) | shift(near_paper, 0, -1)
ink_area = (target >= 0)[inner] & ~near_paper[inner]
offsets = [(1, -2), (-2, 1), (2, 2), (0, -1)]

# [3] misregistration leaves paper gaps between colours
p0 = print_opaque(stencils, [(0, 0)] * 4)
p1 = print_opaque(stencils, offsets)
gaps0 = int(((p0[inner] < 0) & ink_area).sum()); gaps1 = int(((p1[inner] < 0) & ink_area).sum())
check(3, "registration errors of 1 to 2 px open paper gaps where two colours should meet", gaps0 == 0 and gaps1 > 100,
      f"paper showing between inks: {gaps0} px registered, {gaps1} px with offsets {offsets}")

# [4] trapping closes the gaps once the spread covers the error
gaps_by_trap = {}
for t in (1, 2, 3, 4, 5):
    pt = print_opaque(stencils, offsets, trap=t)
    gaps_by_trap[t] = int(((pt[inner] < 0) & ink_area).sum())
rel = max(np.hypot(a[0] - b[0], a[1] - b[1]) for a in offsets for b in offsets)
check(4, "spreading lighter inks under darker ones closes the gaps once the spread exceeds the worst relative offset (our trapping model)",
      gaps_by_trap[5] == 0 and all(gaps_by_trap[k] > gaps_by_trap[k + 1] for k in (1, 2, 3)),
      f"gaps by trap radius {gaps_by_trap}; worst offset between two screens {rel:.1f} px")

# [5] CMYK halftones with translucent inks reproduce a grey ramp
ramp = np.tile(np.linspace(0.05, 0.95, W), (H, 1))            # coverage wanted, 0 = paper
def halftone(cov, angle, pitch):
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    u = (x * c + y * s) / pitch; v = (-x * s + y * c) / pitch
    d = np.hypot(np.mod(u, 1) - 0.5, np.mod(v, 1) - 0.5)
    return d < np.sqrt(cov / np.pi)                           # dot area = coverage
cmyk_ang = {"C": 15, "M": 75, "Y": 0, "K": 45}
k_dots = halftone(ramp, cmyk_ang["K"], 6)
meas = np.array([k_dots[:, j:j + 12].mean() for j in range(0, W, 12)])
want = np.array([ramp[0, j:j + 12].mean() for j in range(0, W, 12)])
k_ok = np.abs(meas[:-1] - want[:-1]).max()
trans = 1 - 0.8 * halftone(np.full((H, W), 0.5), 15, 6) * 1.0
mix = trans * (1 - 0.8 * halftone(np.full((H, W), 0.5), 75, 6))
check(5, "halftone dots give the wanted coverage, and translucent overprints multiply", k_ok < 0.07 and abs(mix.mean() - (1 - 0.8 * 0.5) ** 2) < 0.03,
      f"largest coverage error {k_ok:.3f}; two 50% screens at 15 and 75 degrees average {mix.mean():.3f} vs (1 - 0.4)^2 = 0.36")

# [6] mesh: a stencil opening prints only through open mesh cells; finer mesh keeps thin lines
def through_mesh(stencil, pitch, thread=0.35):
    cells = (np.mod(x, pitch) >= thread * pitch) & (np.mod(y, pitch) >= thread * pitch)
    blot = stencil & cells
    # ink flows a little under each thread: blur by one cell
    k = max(1, int(round(pitch * 0.6)))
    acc = np.zeros_like(blot, float)
    for ddy in range(-k, k + 1):
        for ddx in range(-k, k + 1):
            acc += shift(blot, ddy, ddx)
    return acc > 0
lines = np.zeros((H, W), bool)
for i, w in enumerate((1, 2, 3, 4)):
    lines[:, 30 + i * 50:30 + i * 50 + w] = True
fid = {}
for pitch in (8, 5, 3, 2):
    pr = through_mesh(lines, pitch)
    fid[pitch] = float((pr & lines).sum() / lines.sum() - (pr & ~lines).sum() / lines.sum() * 0.25)
check(6, "finer mesh prints thin lines more faithfully", fid[2] > fid[3] > fid[5] > fid[8],
      f"line fidelity by mesh pitch (px): {{8: {fid[8]:.2f}, 5: {fid[5]:.2f}, 3: {fid[3]:.2f}, 2: {fid[2]:.2f}}}")

# [7] halftone dots near the mesh pitch beat into moire (our model)
def lowfreq_energy(img):
    F = np.abs(np.fft.fftshift(np.fft.fft2(img - img.mean())))
    cy, cx = H // 2, W // 2
    r = np.hypot(*np.mgrid[-cy:H - cy, -cx:W - cx])
    return float(F[(r > 1) & (r < 6)].sum() / F.sum())
mesh_pitch = 3.0
moire = {}
for dot_pitch in (3.3, 6.0, 9.0):
    ht = halftone(np.full((H, W), 0.5), 0, dot_pitch)
    moire[dot_pitch] = lowfreq_energy(through_mesh(ht, int(mesh_pitch)).astype(float))
check(7, "a halftone pitch close to the mesh pitch makes the strongest low-frequency beat", moire[3.3] > moire[6.0] and moire[3.3] > moire[9.0],
      f"share of low-frequency energy: {', '.join(f'{k}: {v:.3f}' for k, v in moire.items())} (mesh pitch {mesh_pitch})")

# [8] four translucent CMYK screens give many colours: solid overprints alone give 16, halftone levels many more
inkrgb = {"C": np.array([0, 1, 1.]), "M": np.array([1, 0, 1.]), "Y": np.array([1, 1, 0.]), "K": np.array([0, 0, 0.])}
def overprint(cov):
    c = np.ones(3)
    for ch, a in cov.items():
        c *= 1 - 0.85 * a * (1 - inkrgb[ch])
    return c
solid = {tuple(np.round(overprint(dict(zip("CMYK", bits))), 3)) for bits in np.ndindex(2, 2, 2, 2)}
levels = np.linspace(0, 1, 6)
many = {tuple(np.round(overprint(dict(zip("CMYK", lv))), 2)) for lv in np.array(np.meshgrid(levels, levels, levels, levels)).reshape(4, -1).T}
check(8, "four translucent screens make 15 distinct solid overprints (C+M+Y equals K here) and hundreds with halftone levels", len(solid) == 15 and len(many) > 300,
      f"{len(solid)} distinct solid colours from 16 combinations; {len(many)} distinct colours from 6 coverage levels per screen (opaque spot inks would need one screen each)")

# render
inkcols = cent[inks]
def to_rgb(pr):
    rgb = np.ones((H, W, 3)) * cent[paper]
    for i in range(4):
        rgb[pr == i] = inkcols[i]
    return np.clip(rgb, 0, 1)
fig = plt.figure(figsize=(16, 9), facecolor="#efeae0")
panels = [(np.clip(art, 0, 1), "scanned artwork"), (to_rgb(target), "4 spot screens, registered"),
          (to_rgb(p1), f"misregistered: {gaps1} px of paper gaps"), (to_rgb(print_opaque(stencils, offsets, trap=5)), "same offsets with 5 px trapping")]
for i, (im, t) in enumerate(panels):
    a = fig.add_axes([0.01 + i * 0.245, 0.45, 0.23, 0.5]); a.imshow(im); a.axis("off"); a.set_title(t, fontsize=10)
for i in range(4):
    a = fig.add_axes([0.01 + i * 0.07, 0.25, 0.065, 0.15]); a.imshow(~stencils[i], cmap="gray"); a.axis("off")
    a.set_title(f"stencil {i + 1}", fontsize=8)
a = fig.add_axes([0.3, 0.05, 0.3, 0.35])
cm = np.ones((H, W, 3))
for ch, col in (("C", [0, 1, 1]), ("M", [1, 0, 1]), ("Y", [1, 1, 0]), ("K", [0, 0, 0])):
    cov = np.clip(ramp * (0.9 if ch != "K" else 0.4) * (1 if ch in "CK" else np.flipud(ramp)), 0.02, 0.95)
    dots = halftone(cov, cmyk_ang[ch], 6)
    cm *= 1 - 0.85 * dots[..., None] * (1 - np.array(col))
a.imshow(cm); a.axis("off"); a.set_title("CMYK halftone screens, translucent overprint", fontsize=10)
a = fig.add_axes([0.66, 0.08, 0.3, 0.3])
a.plot(list(gaps_by_trap), list(gaps_by_trap.values()), "o-"); a.set_xlabel("trap radius (px)"); a.set_ylabel("paper gaps (px)")
a.set_title("trapping vs gaps", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
