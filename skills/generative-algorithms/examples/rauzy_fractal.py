"""Rauzy fractal: the tribonacci word read as a staircase in 3D and projected
onto the contracting plane of its substitution matrix, coloured by letter,
with numerical checks of its tiling properties.

Substitution (the usual tribonacci / Rauzy map): 1 -> 12, 2 -> 13, 3 -> 1.
Letters are unit steps x, y, z; the prefix sums form a staircase that stays
close to the expanding direction. Projecting along that direction (here: the
complex left eigenvector of the matrix) gives a bounded set.

Checks:
 1. word lengths are tribonacci numbers and letter frequencies approach
    1/b, 1/b^2, 1/b^3 with b the tribonacci constant (real root of
    x^3 = x^2 + x + 1), which sum to 1
 2. the projected staircase stays bounded: its radius barely changes from
    10^4 to 2*10^6 points
 3. the three pieces (by letter) have areas in the ratio of the letter
    frequencies and hardly overlap
 4. translates by the lattice spanned by the projections of e1-e2 and e1-e3
    cover a window about once: most pixels exactly once, and the lattice cell
    area matches the fractal's area
 5. render is not blank and runs in reasonable time
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


IMG = {0: [0, 1], 1: [0, 2], 2: [0]}   # letters 1,2,3 stored as 0,1,2


def substitute(w):
    lens = np.array([2, 2, 1])[w]
    starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
    out = np.empty(int(lens.sum()), dtype=np.int8)
    out[starts] = 0                      # every image starts with letter 1
    two = lens == 2
    out[starts[two] + 1] = w[two] + 1    # 1 -> 12, 2 -> 13
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="rauzy_fractal.png")
    args = ap.parse_args()
    t0 = time.time()

    w = np.array([0], dtype=np.int8)
    lengths = [1]
    while len(w) < 2_000_000:
        w = substitute(w)
        lengths.append(len(w))
    T = [1, 2, 4]
    while len(T) < len(lengths):
        T.append(T[-1] + T[-2] + T[-3])
    b = float(np.max(np.roots([1, -1, -1, -1]).real))
    freq = np.bincount(w, minlength=3) / len(w)
    target = np.array([1 / b, 1 / b ** 2, 1 / b ** 3])
    check(1, "tribonacci word", lengths == T and np.allclose(freq, target, atol=1e-5) and abs(target.sum() - 1) < 1e-12,
          f"lengths {lengths[:8]}... = tribonacci; {len(w)} letters, frequencies {np.round(freq, 6).tolist()} "
          f"vs 1/b^k {np.round(target, 6).tolist()}, b = {b:.9f}")

    M = np.array([[1, 1, 1], [1, 0, 0], [0, 1, 0]], dtype=float)   # M[i, j] = count of letter i in s(j)
    vals, vecs = np.linalg.eig(M.T)                                  # left eigenvectors of M
    k = int(np.argmax(np.abs(vals.imag)))
    u = vecs[:, k]                                                   # complex, |eigenvalue| < 1
    steps = u[w]
    z = np.concatenate([[0], np.cumsum(steps)])[:-1]                 # point before each letter
    z = z / np.abs(u[0] - u[1])                                      # scale for readability
    r_small = np.abs(z[:10_000]).max()
    r_big = np.abs(z).max()
    check(2, "bounded projection", abs(vals[k]) < 1 and r_big / r_small < 1.25,
          f"contracting eigenvalue modulus {abs(vals[k]):.6f}; radius {r_small:.4f} at 10^4 points, "
          f"{r_big:.4f} at {len(z)} points")

    # raster the pieces
    res = 900
    x0, x1 = z.real.min(), z.real.max()
    y0, y1 = z.imag.min(), z.imag.max()
    pad = 0.6 * max(x1 - x0, y1 - y0)
    lo = np.array([x0 - pad, y0 - pad])
    span = max(x1 - x0, y1 - y0) + 2 * pad
    h = span / res

    def raster(points):
        ij = np.floor((np.stack([points.real, points.imag], 1) - lo) / h).astype(int)
        ok = (ij >= 0).all(1) & (ij < res).all(1)
        g = np.zeros((res, res), dtype=bool)
        g[ij[ok, 1], ij[ok, 0]] = True
        return g

    pieces = [raster(z[w == c]) for c in range(3)]
    areas = np.array([p.sum() for p in pieces], dtype=float)
    union = pieces[0] | pieces[1] | pieces[2]
    overlap = (pieces[0].astype(int) + pieces[1] + pieces[2] > 1).sum() / union.sum()
    ratio = areas / areas.sum()
    check(3, "piece areas", np.allclose(ratio, target, atol=0.02) and overlap < 0.08,
          f"area shares {np.round(ratio, 4).tolist()} vs frequencies {np.round(target, 4).tolist()}; "
          f"pixels shared by two pieces {overlap:.3%}")

    e = np.eye(3)
    t1 = (u @ (e[0] - e[1])) / np.abs(u[0] - u[1])
    t2 = (u @ (e[0] - e[2])) / np.abs(u[0] - u[1])
    cell = abs((np.conj(t1) * t2).imag)
    area = union.sum() * h * h
    cover = np.zeros((res, res), dtype=np.int16)
    for a in range(-4, 5):
        for c in range(-4, 5):
            cover += raster(z + a * t1 + c * t2)
    m = res // 4
    win = cover[res // 2 - m // 2: res // 2 + m // 2, res // 2 - m // 2: res // 2 + m // 2]
    once = float((win == 1).mean())
    zero = float((win == 0).mean())
    check(4, "periodic tiling", once > 0.85 and zero < 0.02 and abs(area / cell - 1) < 0.08,
          f"window pixels covered once {once:.3f}, never {zero:.4f}; fractal area {area:.4f} vs lattice cell {cell:.4f}")

    fig, axs = plt.subplots(1, 2, figsize=(15, 7.6), facecolor="#101318")
    rgb = np.zeros((res, res, 3))
    bg = np.array([16, 19, 24]) / 255
    rgb[:] = bg
    for c, col in enumerate([(242, 177, 52), (94, 194, 183), (232, 106, 95)]):
        rgb[pieces[c]] = np.array(col) / 255
    ext = [lo[0], lo[0] + span, lo[1], lo[1] + span]
    axs[0].imshow(rgb, origin="lower", extent=ext, interpolation="nearest")
    axs[0].set_xlim(x0 - 0.05, x1 + 0.05)
    axs[0].set_ylim(y0 - 0.05, y1 + 0.05)
    axs[0].set_title("Rauzy fractal: pieces by letter (1 gold, 2 teal, 3 red)", color="#dfe3ea", fontsize=12)
    tile = np.zeros((res, res, 3))
    tile[:] = bg
    palette = np.array([(43, 95, 138), (138, 75, 43), (79, 122, 58), (106, 75, 138), (138, 122, 43), (43, 122, 122)]) / 255
    for a in range(-4, 5):
        for c in range(-4, 5):
            tile[raster(z + a * t1 + c * t2)] = palette[(a + 2 * c) % 6]
    axs[1].imshow(tile, origin="lower", extent=ext, interpolation="nearest")
    axs[1].set_title("translates by the lattice tile the plane", color="#dfe3ea", fontsize=12)
    for a in axs:
        a.set_aspect("equal")
        a.axis("off")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
