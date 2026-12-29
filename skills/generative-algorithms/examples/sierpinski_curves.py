"""Sierpinski arrowhead curve and Sierpinski curve, both from L-systems,
drawn and checked.

Arrowhead: axiom XF, X -> YF+XF+Y, Y -> XF-YF-X, turns of 60 degrees; also
written as the substitution A -> B-A-B, B -> A+B+A. It traces the
Sierpinski triangle.
Sierpinski curve: axiom F--XF--F--XF, X -> XF+G+XF--F--XF+G+X, turns of 45
degrees, F and G both draw (here G is sqrt(2) times F, the diagonal). Closed
curves that fill a square in the limit.

Checks:
 1. arrowhead: the XF system and the A/B substitution trace the same path;
    order n has 3^n segments on the triangular lattice and never revisits a
    point
 2. arrowhead endpoints: with the step halved each order, even orders end at
    the same point and odd orders end at another point, 60 degrees round
 3. arrowhead dimension: the curve meets exactly 3^k of the 4^k level-k
    triangles, giving log 3 / log 2 = 1.585
 4. Sierpinski curve: every order is a closed polygon with no repeated vertex,
    its length roughly doubles each order, and the enclosed share of its
    square (the convex hull, a square at 45 degrees) heads to 5/12
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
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


def lsys(axiom, rules, n):
    s = axiom
    for _ in range(n):
        s = "".join(rules.get(c, c) for c in s)
    return s


def lattice_path(s, step60, draw):
    """Turtle on the triangular lattice with integer coordinates (a, b) for a + b*w,
    w = exp(i pi/3); returns integer array of points. step60: turns are 60 degrees."""
    dirs = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]
    d = 0
    p = (0, 0)
    pts = [p]
    for c in s:
        if c in draw:
            p = (p[0] + dirs[d][0], p[1] + dirs[d][1])
            pts.append(p)
        elif c == "+":
            d = (d + 1) % 6
        elif c == "-":
            d = (d - 1) % 6
    return np.array(pts, dtype=np.int64), d


def to_xy(P):
    return np.stack([P[:, 0] + 0.5 * P[:, 1], P[:, 1] * math.sqrt(3) / 2], 1)


def arrowhead(n):
    return lattice_path(lsys("XF", {"X": "YF+XF+Y", "Y": "XF-YF-X"}, n), True, "F")


def turtle(s, ang, lens):
    a = 0.0
    p = np.zeros(2)
    pts = [p.copy()]
    for c in s:
        if c in lens:
            p = p + lens[c] * np.array([math.cos(a), math.sin(a)])
            pts.append(p.copy())
        elif c == "+":
            a += ang
        elif c == "-":
            a -= ang
    return np.array(pts)


def hull_area(P):
    pts = sorted(set(map(tuple, np.round(P, 9))))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    h = np.array(lower[:-1] + upper[:-1])
    x, y = h[:, 0], h[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="sierpinski_curves.png")
    args = ap.parse_args()
    t0 = time.time()

    ok1 = True
    info = []
    for n in range(1, 10):
        P, _ = arrowhead(n)
        # A -> B-A-B, B -> A+B+A; A and B both draw; the XF system matches starting from B
        s2 = lsys("B", {"A": "B-A-B", "B": "A+B+A"}, n)
        Q, _ = lattice_path(s2, True, "AB")
        same = np.array_equal(P, Q)
        segs = len(P) - 1
        distinct = len({(int(a), int(b)) for a, b in P})
        ok1 &= same and segs == 3 ** n and distinct == len(P)
        if n in (4, 9):
            info.append(f"n={n}: {segs} segments, {distinct} distinct points, same path as A/B: {same}")
    check(1, "arrowhead path", ok1, "; ".join(info))

    ends = []
    for n in range(1, 9):
        P, _ = arrowhead(n)
        xy = to_xy(P) / 2 ** n
        ends.append(tuple(float(v) for v in np.round(xy[-1], 9)))
    even = {ends[n - 1] for n in range(2, 9, 2)}
    odd = {ends[n - 1] for n in range(1, 9, 2)}
    e_pt, o_pt = next(iter(even)), next(iter(odd))
    turn = math.degrees(math.atan2(o_pt[1], o_pt[0]) - math.atan2(e_pt[1], e_pt[0]))
    check(2, "arrowhead endpoints", len(even) == 1 and len(odd) == 1 and abs(abs(turn) - 60) < 1e-6,
          f"even orders all end at {e_pt}, odd orders all end at {o_pt}; the start-to-end direction "
          f"differs by {turn:.1f} degrees (step 1/2^n)")

    # count the level-k triangles (of the gasket's orientation) that hold a segment midpoint
    P10, _ = arrowhead(10)
    Mid = P10[:-1] + P10[1:]          # doubled midpoints, lattice of side 2^11
    counts = []
    for k in range(1, 9):
        s = 11 - k
        a, b = Mid[:, 0], Mid[:, 1]
        up = ((a & ((1 << s) - 1)) + (b & ((1 << s) - 1))) >= (1 << s)
        cells = {(x, y) for x, y, u in zip((a >> s).tolist(), (b >> s).tolist(), up.tolist()) if u}
        counts.append(len(cells))
    target = math.log(3) / math.log(2)
    dim = float(np.polyfit(np.arange(1, 9) * math.log(2), np.log(counts), 1)[0])
    check(3, "arrowhead dimension", counts == [3 ** k for k in range(1, 9)] and abs(dim - target) < 1e-9,
          f"order-10 curve meets {counts} of the 4^k level-k cells of one orientation (= 3^k), "
          f"so the slope is {dim:.4f} = log3/log2")

    shares, lens_ = [], []
    closed_ok = True
    for n in range(1, 8):
        s = lsys("F--XF--F--XF", {"X": "XF+G+XF--F--XF+G+X"}, n)
        P = turtle(s, math.pi / 4, {"F": 1.0, "G": math.sqrt(2)})
        closed = np.allclose(P[0], P[-1])
        verts = len({tuple(v) for v in np.round(P[:-1], 6)})
        closed_ok &= closed and verts == len(P) - 1
        x, y = P[:, 0], P[:, 1]
        A = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
        H = hull_area(P)
        L = np.sum(np.hypot(*np.diff(P, axis=0).T))
        shares.append(float(A / H))
        lens_.append(L / math.sqrt(H))
    growth = [float(b / a) for a, b in zip(lens_, lens_[1:])]
    d = np.diff(shares)
    extrap = shares[-1] + d[-1] * (d[-1] / d[-2]) / (1 - d[-1] / d[-2])
    check(4, "Sierpinski curve area", closed_ok and abs(extrap - 5 / 12) < 0.003 and abs(growth[-1] - 2) < 0.05,
          f"closed simple polygons for n=1..7: {closed_ok}; enclosed share of the hull "
          f"{[round(v, 4) for v in shares]}, geometric extrapolation {extrap:.4f} vs 5/12 = {5 / 12:.4f}; "
          f"length growth per order {[round(g, 3) for g in growth]}")

    fig, axs = plt.subplots(1, 3, figsize=(16, 6), facecolor="#101318")
    for ax, n, col in ((axs[0], 5, "#f2b134"), (axs[1], 8, "#5ec2b7")):
        P, _ = arrowhead(n)
        xy = to_xy(P)
        ax.plot(xy[:, 0], xy[:, 1], color=col, lw=1.2 if n < 6 else 0.5)
        ax.set_title(f"arrowhead curve, order {n} ({3 ** n:,} segments)", color="#dfe3ea", fontsize=12)
    s = lsys("F--XF--F--XF", {"X": "XF+G+XF--F--XF+G+X"}, 4)
    P = turtle(s, math.pi / 4, {"F": 1.0, "G": math.sqrt(2)})
    axs[2].fill(P[:, 0], P[:, 1], color="#2b5f8a", alpha=0.6)
    axs[2].plot(P[:, 0], P[:, 1], color="#e86a5f", lw=0.9)
    axs[2].set_title("Sierpinski curve, order 4 (closed)", color="#dfe3ea", fontsize=12)
    for ax in axs:
        ax.set_aspect("equal")
        ax.axis("off")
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
