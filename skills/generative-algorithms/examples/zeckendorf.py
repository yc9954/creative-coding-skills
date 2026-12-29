"""Zeckendorf representation: every positive integer is a unique sum of
non-consecutive Fibonacci numbers. Drawn as stacked Fibonacci blocks and
checked, together with Fibonacci coding, negafibonacci and Knuth's
Fibonacci multiplication.

Fibonacci numbers here: F1 = 1, F2 = 1, F3 = 2, F4 = 3, ...; a Zeckendorf sum
uses indices >= 2, no two adjacent.

Checks:
 1. for n <= 3000 exactly one non-consecutive Fibonacci sum exists (counted by
    dynamic programming over all subsets), the greedy pick finds it, and the
    examples 11 = 8+3, 31 = 21+8+2, 64 = 55+8+1 hold
 2. as binary strings the representations have no "11", the strings of length
    m number F(m+2), and Fibonacci coding (append a 1) decodes a stream of
    5000 concatenated codes without separators
 3. negafibonacci: every integer in [-3000, 3000] has exactly one
    representation; 24 -> 100101001, -11 = -3 - 8; the code length is odd
    exactly for positive integers
 4. Knuth's circle product a o b = sum F(c_i + d_j) is commutative and
    associative for all a, b, c <= 40
 5. render is not blank and runs in reasonable time
"""
import argparse, itertools, sys, time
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


F = [0, 1, 1]
while len(F) < 60:
    F.append(F[-1] + F[-2])


def fib(i):
    """F(i) for any integer i, with F(-i) = (-1)^(i+1) F(i)."""
    if i >= 0:
        return F[i]
    return F[-i] if (-i) % 2 == 1 else -F[-i]


def zeck(n):
    """Greedy: list of indices (>= 2), largest first."""
    out = []
    i = len(F) - 1
    while n > 0:
        while F[i] > n:
            i -= 1
        out.append(i)
        n -= F[i]
        i -= 2
    return out


def zeck_string(n):
    idx = zeck(n)
    if not idx:
        return "0"
    top = idx[0]
    return "".join("1" if i in idx else "0" for i in range(top, 1, -1))


def count_reps(limit):
    """Number of non-consecutive subsets of {F2, F3, ...} summing to each n <= limit."""
    idx = [i for i in range(2, len(F)) if F[i] <= limit]
    # dp over indices from small to large; state: (sum, last index used?)
    a = np.zeros(limit + 1, dtype=np.int64)  # last index not used
    b = np.zeros(limit + 1, dtype=np.int64)  # last index used
    a[0] = 1
    for i in idx:
        v = F[i]
        na = a + b
        nb = np.zeros_like(a)
        nb[v:] = a[:-v] if v else a
        a, b = na, nb
    return a + b


def fib_encode(n):
    return zeck_string(n)[::-1] + "1"


def fib_decode_stream(bits):
    out, cur, prev = [], [], "0"
    for c in bits:
        if c == "1" and prev == "1":
            out.append(sum(F[i + 2] for i, d in enumerate(cur) if d == "1"))
            cur, prev = [], "0"
            continue
        cur.append(c)
        prev = c
    return out


def negafib_count(lo, hi, K=24):
    """Count representations of each integer in [lo, hi] as sums of F(-1..-K), non-consecutive."""
    from collections import defaultdict
    a = defaultdict(int)
    b = defaultdict(int)
    a[0] = 1
    for k in range(1, K + 1):
        v = fib(-k)
        na = defaultdict(int)
        nb = defaultdict(int)
        for s, c in a.items():
            na[s] += c
            nb[s + v] += c
        for s, c in b.items():
            na[s] += c
        a, b = na, nb
    tot = defaultdict(int)
    for d in (a, b):
        for s, c in d.items():
            if lo <= s <= hi:
                tot[s] += c
    return tot


def negafib(n, K=24):
    """Representation as a set of k (meaning F(-k)), found by search over codes."""
    # build by exhaustive DP with back-pointers is heavy; use a simple greedy on the
    # interval each prefix can reach
    best = None

    def rec(k, rem, used, last):
        nonlocal best
        if best is not None:
            return
        if rem == 0:
            best = list(used)
            return
        if k > K:
            return
        rec(k + 1, rem, used, False)
        if not last:
            used.append(k)
            rec(k + 1, rem - fib(-k), used, True)
            used.pop()
    rec(1, n, [], False)
    return best


def circ(a, b):
    return sum(F[i + j] for i in zeck(a) for j in zeck(b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="zeckendorf.png")
    args = ap.parse_args()
    t0 = time.time()

    N = 3000
    reps = count_reps(N)
    uniq = bool(np.all(reps[1:] == 1))
    greedy_ok = all(sum(F[i] for i in zeck(n)) == n and all(a - b >= 2 for a, b in zip(zeck(n), zeck(n)[1:]))
                    for n in range(1, N + 1))
    ex = {n: [F[i] for i in zeck(n)] for n in (11, 13, 31, 64)}
    ex_ok = ex == {11: [8, 3], 13: [13], 31: [21, 8, 2], 64: [55, 8, 1]}
    check(1, "unique non-consecutive sums", uniq and greedy_ok and ex_ok,
          f"every n <= {N} has exactly 1 representation: {uniq}; greedy valid: {greedy_ok}; examples {ex}")

    no11 = all("11" not in zeck_string(n) for n in range(1, N + 1))
    cnt_ok = all(sum(1 for t in itertools.product("01", repeat=m) if "11" not in "".join(t)) == F[m + 2]
                 for m in range(1, 16))
    rng = np.random.default_rng(7)
    vals = rng.integers(1, 10 ** 9, 5000).tolist()
    stream = "".join(fib_encode(v) for v in vals)
    dec = fib_decode_stream(stream)
    check(2, "binary strings and Fibonacci coding", no11 and cnt_ok and dec == vals,
          f"no '11' in any representation: {no11}; strings of length 1..15 without '11' number F(m+2): {cnt_ok}; "
          f"{len(vals)} codes ({len(stream)} bits) decode back: {dec == vals}")

    nc = negafib_count(-3000, 3000)
    neg_uniq = all(nc.get(s, 0) == 1 for s in range(-3000, 3001))
    r24 = negafib(24)
    code24 = "".join("1" if k in r24 else "0" for k in range(max(r24), 0, -1))
    r11 = sorted(fib(-k) for k in negafib(-11))
    par_ok = True
    for s in list(range(-300, 0)) + list(range(1, 301)):
        r = negafib(s)
        if (max(r) % 2 == 1) != (s > 0):
            par_ok = False
    check(3, "negafibonacci", neg_uniq and code24 == "100101001" and r11 == [-8, -3] and par_ok,
          f"each integer in [-3000, 3000] has 1 representation: {neg_uniq}; 24 -> {code24}; "
          f"-11 = {' + '.join(map(str, r11))}; odd length exactly when positive (|n| <= 300): {par_ok}")

    M = 40
    C = [[circ(a, b) for b in range(M + 1)] for a in range(M + 1)]
    comm = all(C[a][b] == C[b][a] for a in range(M + 1) for b in range(M + 1))
    assoc_bad = 0
    for a in range(1, M + 1):
        for b in range(1, M + 1):
            ab = C[a][b]
            for c in range(1, M + 1):
                if circ(ab, c) != circ(a, C[b][c]):
                    assoc_bad += 1
    check(4, "Knuth circle product", comm and assoc_bad == 0,
          f"commutative for a, b <= {M}: {comm}; associativity over {M ** 3} triples, {assoc_bad} failures; "
          f"2 o 4 = {circ(2, 4)}")

    fig = plt.figure(figsize=(15, 8.6), facecolor="#101318")
    ax = fig.add_axes([0.04, 0.1, 0.92, 0.8], facecolor="#101318")
    cols = plt.cm.viridis(np.linspace(0.1, 0.95, 12))
    for n in range(1, 145):
        y = 0
        for i in sorted(zeck(n)):
            ax.add_patch(plt.Rectangle((n - 0.45, y), 0.9, F[i], color=cols[(i - 2) % 12], lw=0))
            y += F[i]
    ax.set_xlim(0, 145)
    ax.set_ylim(0, 145)
    ax.set_aspect("auto")
    ax.tick_params(colors="#9aa3b2")
    for sp in ax.spines.values():
        sp.set_color("#4a5260")
    handles = [plt.Rectangle((0, 0), 1, 1, color=cols[(i - 2) % 12]) for i in range(2, 13)]
    leg = ax.legend(handles, [str(F[i]) for i in range(2, 13)], title="Fibonacci block", ncol=11, loc="upper left",
                    facecolor="#1b1f27", labelcolor="#dfe3ea", title_fontsize=9, fontsize=9, framealpha=0.9)
    leg.get_title().set_color("#dfe3ea")
    ax.set_title("Zeckendorf representations of 1..144: each column stacks its non-consecutive Fibonacci parts",
                 color="#dfe3ea", fontsize=13)
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
