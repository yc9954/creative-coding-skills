"""Kolakoski sequence: the sequence of 1s and 2s that is its own run-length
encoding (1,2,2,1,1,2,1,2,2,1,2,2,...), generated, checked and drawn.

Generation: read the sequence itself as run lengths; run i (from 1) is made of
1s when i is odd and 2s when i is even.

Checks:
 1. the first 10,000,000 terms start 1,2,2,1,1,2,1,2,2,1,2,2 and their run
    lengths reproduce the sequence
 2. no cube (a block repeated three times in a row) with period up to 300 in
    the first 1,000,000 terms, while squares do occur
 3. density of 1s stays near 1/2 (open problem); at 10^7 terms it is within
    0.0001 of 1/2 and below Nilsson's upper-density bound 0.500080
 4. closed under reversal: every block of length <= 12 seen in the first
    1,000,000 terms also appears reversed, and stage lengths are the sums of
    the stage before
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


def kolakoski(n):
    s = np.zeros(n + 2, dtype=np.int8)
    s[0], s[1], s[2] = 1, 2, 2
    out = 3      # next free slot
    read = 2     # index of the run length being read (0-based)
    val = 1      # value of the next run
    while out < n:
        k = int(s[read])
        s[out:out + k] = val
        out += k
        read += 1
        val = 3 - val
    return s[:n]


def run_lengths(s):
    change = np.flatnonzero(np.diff(s)) + 1
    edges = np.concatenate([[0], change, [len(s)]])
    return np.diff(edges)


def has_cube(s, p):
    e = (s[:-p] == s[p:]).astype(np.int8)
    # a cube of period p starting at i needs e[i .. i+2p-1] all true
    need = 2 * p
    if len(e) < need:
        return False
    c = np.concatenate([[0], np.cumsum(e, dtype=np.int64)])
    win = c[need:] - c[:-need]
    return bool(np.any(win == need))


def factors(s, L):
    w = np.zeros(len(s) - L + 1, dtype=np.int64)
    for j in range(L):
        w = w * 2 + (s[j:len(s) - L + 1 + j] - 1)
    return set(np.unique(w).tolist())


def rev_code(x, L):
    r = 0
    for _ in range(L):
        r = r * 2 + (x & 1)
        x >>= 1
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="kolakoski_sequence.png")
    args = ap.parse_args()
    t0 = time.time()

    N = 10_000_000
    s = kolakoski(N)
    head = s[:12].tolist()
    rl = run_lengths(s)
    m = len(rl) - 1  # last run may be cut short
    self_ok = bool(np.array_equal(rl[:m], s[:m]))
    check(1, "self-describing", head == [1, 2, 2, 1, 1, 2, 1, 2, 2, 1, 2, 2] and self_ok,
          f"starts {head}; {m} run lengths of {N} terms equal the sequence: {self_ok}")

    M = 1_000_000
    sm = s[:M]
    cubes = [p for p in range(1, 301) if has_cube(sm, p)]
    squares = sum(1 for p in range(1, 31)
                  if np.any(np.convolve((sm[:-p] == sm[p:]).astype(int), np.ones(p, int), "valid") == p))
    check(2, "cube-free", not cubes and squares > 0,
          f"cubes with period 1..300 in {M} terms: {len(cubes)}; periods 1..30 with a square: {squares}")

    dens = {}
    for e in range(2, 8):
        n = 10 ** e
        dens[n] = float(np.count_nonzero(s[:n] == 1)) / n
    d7 = dens[10 ** 7]
    check(3, "density of 1s", abs(d7 - 0.5) < 1e-4 and d7 < 0.500080,
          "; ".join(f"10^{len(str(n)) - 1}: {d:.6f}" for n, d in dens.items()) + " (Nilsson bound 0.500080)")

    miss = 0
    tot = 0
    for L in range(2, 13):
        f = factors(sm, L)
        tot += len(f)
        miss += sum(1 for x in f if rev_code(x, L) not in f)
    # stages: start from "12" and expand by reading itself as run lengths
    st = [np.array([1, 2], dtype=np.int8)]
    for _ in range(25):
        prev = st[-1]
        nxt = np.repeat(np.where(np.arange(len(prev)) % 2 == 0, 1, 2).astype(np.int8), prev)
        st.append(nxt)
    stage_ok = all(len(st[i + 1]) == int(st[i].sum()) for i in range(len(st) - 1)) and \
        all(np.array_equal(st[i], s[:len(st[i])]) for i in range(2, len(st)) if len(st[i]) <= N)
    check(4, "reversal and stages", miss == 0 and stage_ok,
          f"{tot} distinct blocks of length 2..12, {miss} without their reverse; "
          f"stage lengths {[len(x) for x in st[:8]]}..., each the sum of the stage before and a prefix of the sequence: {stage_ok}")

    fig = plt.figure(figsize=(15, 9), facecolor="#101318")
    ax = fig.add_axes([0.03, 0.55, 0.94, 0.38])
    W = 160
    grid = s[: W * 60].reshape(60, W)
    ax.imshow(grid, cmap=matplotlib.colors.ListedColormap(["#f2b134", "#2b5f8a"]), aspect="auto",
              interpolation="nearest")
    ax.axis("off")
    ax.set_title("Kolakoski sequence, 9,600 terms in rows of 160 (gold = 1, blue = 2)", color="#dfe3ea", fontsize=12)
    ax2 = fig.add_axes([0.06, 0.08, 0.42, 0.36], facecolor="#101318")
    xs = np.unique(np.logspace(1, 7, 400).astype(int))
    c1 = np.cumsum(s == 1)
    ax2.semilogx(xs, c1[xs - 1] / xs - 0.5, color="#5ec2b7", lw=1.2)
    ax2.axhline(0, color="#4a5260", lw=0.8)
    ax2.set_title("density of 1s minus 1/2", color="#dfe3ea", fontsize=11)
    ax3 = fig.add_axes([0.55, 0.08, 0.42, 0.36], facecolor="#101318")
    walk = np.cumsum(np.where(s[:200_000] == 1, 1, -1))
    ax3.plot(walk, color="#e86a5f", lw=0.6)
    ax3.set_title("walk: +1 for a 1, -1 for a 2 (200,000 steps)", color="#dfe3ea", fontsize=11)
    for a in (ax2, ax3):
        a.tick_params(colors="#9aa3b2")
        for sp in a.spines.values():
            sp.set_color("#4a5260")
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
