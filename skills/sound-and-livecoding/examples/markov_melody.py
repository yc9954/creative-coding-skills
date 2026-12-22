#!/usr/bin/env python3
"""Markov-chain melodies: learn transition counts from tunes, generate new ones at order 0..4, write MIDI.

As in MIT 21M.380 (Algorithmic and Generative Music, 2010, "Probability and Markov Chains"): a chain of
order k looks at the last k states and picks the next one with weights equal to how often each
successor followed that context in the source. Order 0 is the plain distribution of states. Higher
orders sound more like the source, until they copy it. Pitch and rhythm are learned as two
separate chains here, as in the lecture's Mozart example.

The corpus is two public-domain tunes typed in by hand (Beethoven's "Ode to Joy" theme and the
traditional "Frere Jacques"), as MIDI note numbers and beats. Our own code; a minimal MIDI writer
and reader are included so the check can read the file back.

    python3 markov_melody.py --out markov_melody.png [--mid out.mid]   (render + 10 checks, exit 1 on failure)
"""
import argparse, math, struct, sys, time
from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageDraw

ODE = [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62,
       64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60]
ODE_D = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.5, 0.5, 2,
         1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.5, 0.5, 2]
FJ = [60, 62, 64, 60, 60, 62, 64, 60, 64, 65, 67, 64, 65, 67,
      67, 69, 67, 65, 64, 60, 67, 69, 67, 65, 64, 60, 60, 55, 60, 60, 55, 60]
FJ_D = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 2,
        0.5, 0.5, 0.5, 0.5, 1, 1, 0.5, 0.5, 0.5, 0.5, 1, 1, 1, 1, 2, 1, 1, 2]


class Markov:
    def __init__(self, order):
        self.k = order
        self.table = defaultdict(Counter)

    def learn(self, seq, cyclic=False):
        s = list(seq) + (list(seq[:self.k]) if cyclic else [])
        for i in range(self.k, len(s)):
            self.table[tuple(s[i - self.k:i])][s[i]] += 1
        return self

    def probs(self, ctx):
        c = self.table.get(tuple(ctx))
        if not c:
            return None
        tot = sum(c.values())
        return {s: n / tot for s, n in c.items()}


def generate(models, start, n, rng, stats=None):
    """models: list indexed by order 0..K. Back off to lower orders at a dead end (unseen context)."""
    out = list(start)
    K = len(models) - 1
    for _ in range(n):
        for k in range(K, -1, -1):
            p = models[k].probs(out[len(out) - k:] if k else [])
            if p:
                if stats is not None and k < K:
                    stats["backoff"] += 1
                keys = sorted(p)
                out.append(keys[rng.choice(len(keys), p=[p[s] for s in keys])])
                break
    return out[len(start):]


def ngrams(seq, n):
    return {tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)}


def entropy_rate(model):
    """Average bits per step: sum over contexts of P(context) * H(next | context), contexts weighted by counts."""
    tot = sum(sum(c.values()) for c in model.table.values())
    h = 0.0
    for c in model.table.values():
        n = sum(c.values())
        h += n / tot * -sum(v / n * math.log2(v / n) for v in c.values())
    return h


# ---- minimal MIDI (format 0, one track) -------------------------------------------------------
def vlq(x):
    b = [x & 0x7F]
    x >>= 7
    while x:
        b.insert(0, 0x80 | (x & 0x7F))
        x >>= 7
    return bytes(b)


def write_midi(path, notes, durs, tpq=480):
    ev = b""
    for p, d in zip(notes, durs):
        ev += vlq(0) + bytes([0x90, p, 90]) + vlq(int(round(d * tpq))) + bytes([0x80, p, 0])
    ev += vlq(0) + b"\xff\x2f\x00"
    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, tpq) + b"MTrk" + struct.pack(">I", len(ev)) + ev)


def read_midi(path):
    data = open(path, "rb").read()
    tpq = struct.unpack(">H", data[12:14])[0]
    i, end = 22, len(data)
    notes, durs, t, on = [], [], 0, {}
    while i < end:
        d = 0
        while True:
            b = data[i]; i += 1
            d = (d << 7) | (b & 0x7F)
            if not b & 0x80:
                break
        t += d
        st = data[i]
        if st == 0xFF:
            break
        p, v = data[i + 1], data[i + 2]
        i += 3
        if st & 0xF0 == 0x90 and v:
            on[p] = t
        else:
            notes.append(p)
            durs.append((t - on.pop(p)) / tpq)
    return notes, durs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="markov_melody.png")
    ap.add_argument("--mid", default=None)
    ap.add_argument("--seed", type=int, default=12)
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1. the lecture's AUma example: counts of states in 0 1 1 1 1 0 1 2 3 4 0 0 2 1 3 2 4 0 0
    seq = [0, 1, 1, 1, 1, 0, 1, 2, 3, 4, 0, 0, 2, 1, 3, 2, 4, 0, 0]
    m0 = Markov(0).learn(seq)
    counts = dict(m0.table[()])
    check(1, "zeroth-order counts match the lecture's a=6|b=6|c=3|d=2|e=2", [counts[s] for s in range(5)] == [6, 6, 3, 2, 2],
          f"counts {[counts[s] for s in range(5)]}; first-order successors of 0: {dict(Markov(1).learn(seq).table[(0,)])}")

    # 2.-3. first order on a cyclic source: generated transition frequencies -> the matrix; stationary = source mix
    corpus = ODE + FJ
    m1 = Markov(1).learn(corpus, cyclic=True)
    states = sorted(set(corpus))
    ix = {s: i for i, s in enumerate(states)}
    P = np.zeros((len(states), len(states)))
    for (a,), c in m1.table.items():
        for b, n in c.items():
            P[ix[a], ix[b]] = n
    P /= P.sum(1, keepdims=True)
    rng = np.random.default_rng(args.seed)
    g = generate([Markov(0).learn(corpus), m1], [corpus[0]], 200000, rng)
    C = np.zeros_like(P)
    for a, b in zip(g[:-1], g[1:]):
        C[ix[a], ix[b]] += 1
    Pe = C / C.sum(1, keepdims=True)
    check(2, "generated transition frequencies converge to the learned matrix", np.abs(Pe - P).max() < 0.01 and np.allclose(P.sum(1), 1),
          f"{len(states)} pitches, rows sum to 1; max |empirical - P| over 200k steps {np.abs(Pe - P).max():.4f}")
    w, v = np.linalg.eig(P.T)
    pi = np.real(v[:, np.argmin(np.abs(w - 1))])
    pi /= pi.sum()
    src = np.array([corpus.count(s) for s in states], float) / len(corpus)
    emp = np.array([g.count(s) for s in states], float) / len(g)
    check(3, "stationary distribution = pitch mix of the (cyclic) source = long-run output",
          np.abs(pi - src).max() < 1e-12 and np.abs(emp - pi).max() < 0.005,
          f"|pi - source| {np.abs(pi - src).max():.1e}, |output - pi| {np.abs(emp - pi).max():.4f}; most common pitch {states[int(np.argmax(pi))]} at {pi.max():.3f}")

    # 4.-7. higher order -> closer to the source; loops; dead ends; entropy (each tune learned on its own)
    models = []
    for k in range(6):
        m = Markov(k)
        m.learn(ODE)
        m.learn(FJ)
        models.append(m)
    src6 = ngrams(ODE, 6) | ngrams(FJ, 6)
    copy, traps, backs = [], [], []
    for K in range(6):
        fr, tr, bk = [], 0, 0
        for s_ in range(50):
            st = {"backoff": 0}
            out = generate(models[:K + 1], ODE[:K], 40, np.random.default_rng(1000 * K + s_), st)
            bk += st["backoff"]
            fr.append(np.mean([tuple(out[i:i + 6]) in src6 for i in range(len(out) - 5)]))
            tail = generate(models[:K + 1], ODE[:K], 400, np.random.default_rng(1000 * K + s_))[-60:]
            tr += any(all(tail[i] == tail[i + per] for i in range(len(tail) - per)) for per in range(1, 8))
        copy.append(float(np.mean(fr)))
        traps.append(tr)
        backs.append(bk)
    check(4, "the greater the order, the more the output copies the source",
          all(copy[i] < copy[i + 1] for i in range(5)) and copy[1] < 0.1 and copy[5] > 0.9,
          "share of 6-note runs found in the tunes (40 notes x 50 runs) at order 0..5: " + ", ".join(f"{c:.3f}" for c in copy))
    allowed_ok = True
    for K in range(1, 5):
        out = generate(models[:K + 1], ODE[:K], 2000, np.random.default_rng(K))
        allowed = ngrams(ODE, K + 1) | ngrams(FJ, K + 1)
        allowed_ok &= all(tuple(out[i:i + K + 1]) in allowed for i in range(len(out) - K))
    check(5, "every (k+1)-note run of an order-k output occurs in a tune (k = 1..4)", allowed_ok,
          "2000 notes per order, no back-off needed below order 5")
    check(6, "orders 3-4 fall into the tunes' closing loop; order 5 hits dead ends, backs off and escapes",
          traps[3] == 50 and traps[4] == 50 and traps[5] < 10 and backs[5] > 0 and sum(backs[:5]) == 0,
          f"runs ending in a repeating figure of period <= 7 (out of 50) at order 0..5: {traps}; back-off steps {backs}")

    # 7. entropy rate falls with order
    H = [entropy_rate(models[k]) for k in range(6)]
    check(7, "bits per note fall as the order grows", all(H[i] > H[i + 1] for i in range(5)),
          "entropy rate order 0..5: " + ", ".join(f"{h:.2f}" for h in H) + " bits")

    # 8. rhythm as its own chain: generated durations use only source values, mean near the source's
    dur_corpus = ODE_D + FJ_D
    dm = [Markov(k).learn(dur_corpus, cyclic=True) for k in range(3)]
    gd = generate(dm, dur_corpus[:2], 20000, np.random.default_rng(args.seed))
    check(8, "rhythm chain stays in the source's vocabulary and mean",
          set(gd) <= set(dur_corpus) and abs(np.mean(gd) - np.mean(dur_corpus)) < 0.05,
          f"durations used {sorted(set(gd))}; mean {np.mean(gd):.3f} vs source {np.mean(dur_corpus):.3f} beats")

    # 9. MIDI round trip of a 32-note order-2 tune
    rng = np.random.default_rng(args.seed)
    tune = generate(models[:3], corpus[:2], 32, rng)
    tdur = generate(dm, dur_corpus[:2], 32, rng)
    path = args.mid or "/tmp/cc_markov_melody.mid"
    write_midi(path, tune, tdur)
    rn, rd = read_midi(path)
    check(9, "MIDI file reads back the same notes and durations", rn == tune and np.allclose(rd, tdur),
          f"{len(rn)} notes, {sum(rd):.1f} beats; pitches {min(rn)}..{max(rn)}")

    # 10. piano rolls: source, order 1, order 2, order 4
    rolls = [("source: Ode to Joy + Frere Jacques", corpus, dur_corpus)]
    for K in (1, 2, 4):
        r = np.random.default_rng(100 + K)
        rolls.append((f"order {K}", generate(models[:K + 1], corpus[:K], 62, r), generate(dm, dur_corpus[:2], 62, r)))
    W, rowh = 1100, 120
    img = Image.new("RGB", (W, rowh * len(rolls) + 20), (250, 248, 242))
    d = ImageDraw.Draw(img)
    lo, hi = 53, 71
    cols = [(60, 60, 60), (200, 90, 60), (60, 130, 200), (120, 70, 170)]
    for r, (lab, notes, durs) in enumerate(rolls):
        y0 = 10 + r * rowh
        d.text((10, y0), lab, fill=(40, 40, 40))
        for p in range(lo, hi + 1):
            if p % 12 in (1, 3, 6, 8, 10):
                yy = y0 + 18 + (hi - p) * (rowh - 28) / (hi - lo + 1)
                d.rectangle((10, yy, W - 10, yy + (rowh - 28) / (hi - lo + 1)), fill=(238, 235, 228))
        beat_w = (W - 20) / max(sum(durs), 1) * 0.98
        x = 10.0
        for p, du in zip(notes, durs):
            yy = y0 + 18 + (hi - p) * (rowh - 28) / (hi - lo + 1)
            d.rectangle((x + 1, yy, x + du * beat_w - 1, yy + (rowh - 28) / (hi - lo + 1) - 1), fill=cols[r])
            x += du * beat_w
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
