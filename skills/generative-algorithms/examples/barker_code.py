"""Barker codes: +1/-1 sequences whose shifted copies barely correlate, searched exhaustively and used for pulse compression.

From the Wikipedia article: a Barker sequence has every off-peak aperiodic autocorrelation of size at most 1; the
known ones have lengths 2, 3, 4, 5, 7, 11 and 13 (e.g. 13: + + + + + - - + + - + - +); odd lengths above 13 are
ruled out and even lengths above 4 are open but excluded far beyond anything searched here; radar and sonar use
lengths 11 and 13 for pulse compression with sidelobes about 1/N of the peak; IEEE 802.11b spreads its 1 and 2
Mbit/s modes with the length-11 code.

Our version (own code): an exhaustive vectorised search over every sign pattern up to length 24, a matched-filter
radar demo with two close targets, and a spread-spectrum bit-error test for the 11-chip code.

Run: python3 barker_code.py --out barker_code.png      (numpy + matplotlib, under a minute)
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
ap.add_argument("--out", default="barker_code.png")
ap.add_argument("--max-len", type=int, default=24)
args = ap.parse_args()

KNOWN = {3: "++-", 5: "+++-+", 7: "+++--+-", 11: "+++---+--+-", 13: "+++++--++-+-+"}
arr = lambda s: np.array([1 if c == "+" else -1 for c in s])

def acorr(a):
    n = len(a)
    return np.array([int(a[:n - v] @ a[v:]) for v in range(n)])

# [1] the article's codes have off-peak autocorrelation of size at most 1
ok1 = {n: int(np.abs(acorr(arr(s))[1:]).max()) for n, s in KNOWN.items()}
check(1, "the listed codes of length 3, 5, 7, 11, 13 have off-peak autocorrelation at most 1", all(v <= 1 for v in ok1.values()),
      f"largest off-peak value per length: {ok1}")

# [2] exhaustive search over all 2^n sign patterns, n = 2..max_len
def barker_count(n):
    total, found = 0, None
    chunk = 1 << min(n, 18)
    for start in range(0, 1 << (n - 1), chunk):              # first sign fixed to +1 (negation symmetry)
        idx = np.arange(start, min(start + chunk, 1 << (n - 1)), dtype=np.int64)
        bits = ((idx[:, None] >> np.arange(n - 1)) & 1).astype(np.int8)
        S = np.concatenate([np.ones((len(idx), 1), np.int8), 1 - 2 * bits], 1).astype(np.int16)
        good = np.ones(len(idx), bool)
        for v in range(1, n):
            c = (S[:, :n - v] * S[:, v:]).sum(1)
            good &= np.abs(c) <= 1
            if not good.any():
                break
        total += int(good.sum())
        if found is None and good.any():
            found = "".join("+" if x > 0 else "-" for x in S[np.argmax(good)])
    return 2 * total, found
res = {n: barker_count(n) for n in range(2, args.max_len + 1)}
lengths = [n for n, (c, _) in res.items() if c]
check(2, f"exhaustive search to length {args.max_len}: Barker codes exist only for 2, 3, 4, 5, 7, 11, 13", lengths == [2, 3, 4, 5, 7, 11, 13],
      f"lengths with codes {lengths}; counts (all signs and reversals) {[(n, res[n][0]) for n in lengths]}; {time.time() - T0:.0f} s")

# [3] every code found is the listed one up to negation, reversal or alternating sign flips
def variants(a):
    alt = a * (-1) ** np.arange(len(a))
    out = set()
    for b in (a, -a, a[::-1], -a[::-1], alt, -alt, alt[::-1], -alt[::-1]):
        out.add("".join("+" if x > 0 else "-" for x in b))
    return out
match = {n: res[n][1] in variants(arr(KNOWN[n])) for n in KNOWN}
check(3, "the search finds the article's codes (up to negation, reversal and alternating flips)", all(match.values()),
      f"first code found per length: {[(n, res[n][1]) for n in KNOWN]}")

# [4] periodic autocorrelation of the 7- and 11-chip codes is -1 everywhere off peak
def pcorr(a):
    return np.array([int(a @ np.roll(a, v)) for v in range(len(a))])
check(4, "periodic autocorrelation of the 7- and 11-chip codes is flat at -1", set(pcorr(arr(KNOWN[7]))[1:]) == {-1} and set(pcorr(arr(KNOWN[11]))[1:]) == {-1},
      f"13-chip periodic off-peak values: {sorted(set(int(x) for x in pcorr(arr(KNOWN[13]))[1:]))}")

# [5] pulse compression: two targets 4 range cells apart
rng = np.random.default_rng(7)
code = arr(KNOWN[13]); N = 400
def echo(pulse):
    x = np.zeros(N)
    for pos, amp in ((150, 1.0), (154, 0.7)):
        x[pos:pos + len(pulse)] += amp * pulse
    return x + rng.normal(0, 0.4, N)
rx_code = echo(code)
mf = np.correlate(rx_code, code, mode="full")[len(code) - 1:]
plain = np.ones(13)                                           # same energy, no phase code
rx_plain = echo(plain)
mf_p = np.correlate(rx_plain, plain, mode="full")[len(plain) - 1:]
def peaks(y, thr):
    return [i for i in range(1, len(y) - 1) if y[i] > y[i - 1] and y[i] >= y[i + 1] and y[i] > thr]
pk_c = peaks(mf, 0.5 * mf.max())
def valley(pulse):                                            # noise-free: dip between the two targets relative to the smaller peak
    x = np.zeros(N)
    for pos, amp in ((150, 1.0), (154, 0.7)):
        x[pos:pos + len(pulse)] += amp * pulse
    y = np.correlate(x, pulse, mode="full")[len(pulse) - 1:]
    return y[151:154].min() / min(y[150], y[154])
v_c, v_p = valley(code), valley(plain)
check(5, "the 13-chip code separates two targets 4 cells apart; an uncoded pulse of the same energy does not",
      sorted(pk_c) == [150, 154] and v_c < 0.3 and v_p > 0.9,
      f"with noise the coded peaks sit at {pk_c}; noise-free dip between targets {v_c:.2f} coded vs {v_p:.2f} uncoded (no dip)")

# [6] range sidelobes about 1/13 of the peak without noise
clean = np.correlate(np.concatenate([np.zeros(20), code, np.zeros(20)]), code, mode="full")
side = np.sort(np.abs(clean))[-2] / np.abs(clean).max()
check(6, "noise-free range sidelobes are 1/13 of the peak (-22.3 dB)", abs(side - 1 / 13) < 1e-9, f"ratio {side:.4f} = {20 * np.log10(side):.1f} dB")

# [7] 802.11-style spreading: the 11-chip code buys about 10 log10(11) = 10.4 dB
bits = rng.integers(0, 2, 20000) * 2 - 1
c11 = arr(KNOWN[11])
sigma = 2.2                                                   # per-chip noise
tx = np.kron(bits, c11)
rx = tx + rng.normal(0, sigma, tx.size)
dec = np.sign(rx.reshape(-1, 11) @ c11)
ber_spread = float((dec != bits).mean())
rx1 = bits + rng.normal(0, sigma, bits.size)
ber_plain = float((np.sign(rx1) != bits).mean())
from math import erfc, sqrt
pred = 0.5 * erfc(sqrt(11) / (sigma * sqrt(2)))
check(7, "despreading the 11-chip code cuts bit errors as predicted for a 10.4 dB gain", ber_spread < ber_plain / 5 and abs(ber_spread - pred) < 0.01,
      f"bit error rate {ber_plain:.3f} unspread vs {ber_spread:.4f} spread (predicted {pred:.4f})")

# [8] a random 13-chip sequence has much higher sidelobes
rand_psl = [int(np.abs(acorr(rng.choice([-1, 1], 13))[1:]).max()) for _ in range(2000)]
check(8, "random 13-chip sequences have peak sidelobes above 1", min(rand_psl) >= 1 and np.mean(rand_psl) > 2.5 and sum(p == 1 for p in rand_psl) < 20,
      f"mean peak sidelobe {np.mean(rand_psl):.2f}; {sum(p == 1 for p in rand_psl)} of 2000 hit 1 (those are Barker codes)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f5f2eb")
cols = plt.get_cmap("tab10")
for i, (n, s) in enumerate(sorted(KNOWN.items())):
    a = fig.add_axes([0.03 + i * 0.19, 0.72, 0.17, 0.22])
    x = arr(s)
    a.bar(range(n), x, color=["#1f6feb" if v > 0 else "#d1495b" for v in x], width=0.9)
    a.set_ylim(-1.4, 1.4); a.axis("off"); a.set_title(f"length {n}: {s}", fontsize=10, family="monospace")
    b = fig.add_axes([0.03 + i * 0.19, 0.45, 0.17, 0.22])
    full = np.correlate(x, x, mode="full")
    b.stem(np.arange(-n + 1, n), full, basefmt=" ", linefmt="C7-", markerfmt="o")
    b.set_ylim(-2, 14); b.set_yticks([0, n]); b.tick_params(labelsize=8)
    b.set_title("autocorrelation", fontsize=9)
a = fig.add_axes([0.05, 0.06, 0.55, 0.3])
r = np.arange(N)
a.plot(r, mf_p / 13, color="#999", lw=1.2, label="uncoded pulse after matched filter")
a.plot(r, mf / 13, color="#1f6feb", lw=1.4, label="13-chip Barker after matched filter")
a.axvline(150, color="#d1495b", ls=":"); a.axvline(154, color="#d1495b", ls=":")
a.set_xlim(120, 190); a.legend(fontsize=9); a.set_xlabel("range cell"); a.set_title("two targets 4 cells apart", fontsize=10)
a = fig.add_axes([0.68, 0.06, 0.28, 0.3])
a.hist(rand_psl, bins=np.arange(0.5, 8.5), color="#7a8fa6"); a.axvline(1, color="#d1495b", lw=2)
a.set_xlabel("peak sidelobe of random 13-chip sequences"); a.set_title("2000 random codes vs Barker (red)", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
