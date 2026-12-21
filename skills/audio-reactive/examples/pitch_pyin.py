#!/usr/bin/env python3
"""pYIN: YIN with a probability for every pitch candidate, then an HMM that picks a smooth pitch track and decides
voiced / unvoiced. For visuals that follow a singer through noise without octave flicker.

From Mauch and Dixon, "pYIN: a fundamental frequency estimator using probabilistic threshold distributions"
(ICASSP 2014):
  Stage 1. YIN picks the first dip of d'(tau) below a threshold s. Put a prior on s instead (Beta distributions
  with means 0.10, 0.15 or 0.20, over s = 0.01 .. 1.00 in 100 steps) and give each dip the prior mass of the
  thresholds that would pick it. When no dip is below s, YIN's global-minimum fallback gets that mass times
  p_a = 0.01. The mass left over is the probability that the frame is unvoiced.
  Stage 2. An HMM with 480 pitch bins (55 Hz to 880 Hz, 10 cents each), each with a voiced and an unvoiced state.
  Voiced observation 0.5 x the candidate probability in the bin, unvoiced 0.5 x (1 - total candidate probability);
  stay voiced/unvoiced with 0.99; pitch moves at most 25 bins per frame with triangular weights. Viterbi decodes.
Our choices where the paper's summary left them open: Beta(2, b) with b set by the mean; one bin per candidate
(nearest); the output frequency is the candidate nearest the decoded bin; the prior with mean 0.20 by default.

Findings recorded by the checks (ours, on synthetic voices): the HMM's main gift to visuals is steadiness:
the voiced/unvoiced flag switches about as often as the truth does, where thresholded YIN flickers 2-4x more.
Pitch errors were already rare with our YIN fallback. In noise the unvoiced weighting wins easily: with the
mean-0.10 prior a melody at 10 dB SNR came out entirely unvoiced; the mean-0.20 prior keeps most of it.

Reuses YIN's difference function, d' and parabolic interpolation from pitch_yin.py.

  python3 pitch_pyin.py --out pitch_pyin.png        # runs the checks and draws YIN vs pYIN on a noisy melody

No code copied; written from the paper's description.
"""
import argparse
import math
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

import pitch_yin as py

SR, W, TMIN, TMAX = py.SR, py.W, py.TMIN, py.TMAX
THRESH = np.arange(1, 101) / 100.0
NBINS, FLO, CENTS = 480, 55.0, 10.0
P_ABS = 0.01
MAX_JUMP = 25
SELF_VOICING = 0.99


def beta_prior(mean, a=2.0):
    """Discrete Beta(a, b) over THRESH, b from the mean a / (a + b)."""
    b = a * (1 - mean) / mean
    x = THRESH
    logpdf = (a - 1) * np.log(x) + (b - 1) * np.log(np.clip(1 - x, 1e-12, None)) \
        - (math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b))
    w = np.exp(logpdf)
    w[-1] = 0.0                                   # s = 1 has density 0 for b > 1
    return w / w.sum()


# ---------- stage 1 ----------

def candidates(frame, prior):
    """[(freq, probability)] for one frame."""
    d = py.difference(frame)
    dp = py.cmnd(d)
    seg = dp[TMIN:TMAX]
    i = np.arange(1, len(seg) - 1)
    is_min = (seg[i] < seg[i - 1]) & (seg[i] <= seg[i + 1])
    taus = TMIN + i[is_min]
    if len(taus) == 0:
        return []
    vals = dp[taus]
    out = {}
    prev_min = np.inf
    for t, v in zip(taus, vals):
        # thresholds that skip every earlier dip (s <= their minimum) but catch this one (s > v)
        mass = prior[(THRESH > v) & (THRESH <= prev_min)].sum()
        if mass > 0:
            out[t] = out.get(t, 0.0) + mass
        prev_min = min(prev_min, v)
    g = int(taus[np.argmin(vals)])
    none_below = prior[THRESH <= vals.min()].sum()
    if none_below > 0:
        out[g] = out.get(g, 0.0) + P_ABS * none_below
    return [(SR / py.parabola(d, t), p) for t, p in out.items()]


def frames(x, fps):
    n = int(len(x) / SR * fps)
    pad = np.concatenate([x, np.zeros(W + TMAX)])
    for k in range(n):
        s = int(round(k * SR / fps))
        yield k, pad[s: s + W + TMAX]


# ---------- stage 2 ----------

def bin_of(f):
    return int(round(1200 * math.log2(f / FLO) / CENTS))


def bin_freq(m):
    return FLO * 2 ** (m * CENTS / 1200)


def transition_log():
    """log P(state' | state) for 2 * NBINS states: voiced bins first, then unvoiced."""
    k = np.arange(-MAX_JUMP, MAX_JUMP + 1)
    tri = (MAX_JUMP + 1 - np.abs(k)).astype(float)
    m = np.arange(NBINS)
    J = m[None, :] - m[:, None]                   # J[from, to]
    P = np.where(np.abs(J) <= MAX_JUMP, tri[np.clip(J + MAX_JUMP, 0, 2 * MAX_JUMP)], 0.0)
    P /= P.sum(1, keepdims=True)                  # normalised from each source bin (edges included)
    T = np.zeros((2 * NBINS, 2 * NBINS))
    T[:NBINS, :NBINS] = P * SELF_VOICING
    T[NBINS:, NBINS:] = P * SELF_VOICING
    T[:NBINS, NBINS:] = P * (1 - SELF_VOICING)
    T[NBINS:, :NBINS] = P * (1 - SELF_VOICING)
    with np.errstate(divide="ignore"):
        return np.log(T)


def viterbi(logobs, logT, logpi):
    n, S = logobs.shape
    delta = logpi + logobs[0]
    back = np.zeros((n, S), np.int32)
    for k in range(1, n):
        sc = delta[:, None] + logT
        back[k] = np.argmax(sc, 0)
        delta = sc[back[k], np.arange(S)] + logobs[k]
    path = np.zeros(n, int)
    path[-1] = int(np.argmax(delta))
    for k in range(n - 1, 0, -1):
        path[k - 1] = back[k, path[k]]
    return path


def pyin(x, fps=100, prior_mean=0.2, logT=None):
    prior = beta_prior(prior_mean)
    cands, obs = [], np.zeros((int(len(x) / SR * fps), 2 * NBINS))
    for k, fr in frames(x, fps):
        if np.dot(fr[:W], fr[:W]) < 1e-8 * W:
            c = []
        else:
            c = [(f, p) for f, p in candidates(fr, prior) if FLO <= f < bin_freq(NBINS - 0.5)]
        cands.append(c)
        tot = 0.0
        for f, p in c:
            obs[k, bin_of(f)] += 0.5 * p
            tot += p
        obs[k, NBINS:] = 0.5 * max(1.0 - tot, 0.0)
    logT = transition_log() if logT is None else logT
    with np.errstate(divide="ignore"):
        logobs = np.log(np.maximum(obs, 1e-300))
    path = viterbi(logobs, logT, np.full(2 * NBINS, -math.log(2 * NBINS)))
    f0 = np.full(len(path), np.nan)
    for k, s in enumerate(path):
        if s < NBINS and cands[k]:
            f0[k] = min(cands[k], key=lambda fp: abs(bin_of(fp[0]) - s))[0]
    return f0, cands


def yin_track(x, fps=100, voicing=0.25):
    return np.array([r[1] for r in py.track(x, fps=fps, voicing=voicing)])


# ---------- evaluation ----------

def truth_frames(f0s, n, fps):
    """True f0 at each analysis window's centre; None where the window is not wholly voiced or unvoiced."""
    out = []
    for k in range(n):
        s = int(round(k * SR / fps))
        w = f0s[s: s + W]
        if len(w) < W:
            out.append(None)
        elif np.all(np.isnan(w)):
            out.append(np.nan)
        elif np.any(np.isnan(w)):
            out.append(None)
        else:
            out.append(float(np.median(w)))
    return out


def score(est, truth):
    v = [(e, t) for e, t in zip(est, truth) if t is not None and not np.isnan(t)]
    u = [e for e, t in zip(est, truth) if t is not None and np.isnan(t)]
    both = [(e, t) for e, t in v if not np.isnan(e)]
    cents = np.array([1200 * abs(math.log2(e / t)) for e, t in both])
    octave = int(np.sum(np.abs(cents - 1200) < 100))
    return {"gross": float(np.mean(cents > 50)) if len(cents) else 0.0, "octave": octave,
            "recall": len(both) / max(len(v), 1), "false_alarm": float(np.mean([not np.isnan(e) for e in u])) if u else 0.0,
            "voiced_frames": len(v), "cents_med": float(np.median(cents)) if len(cents) else 0.0}


def noisy(x, f0s, snr, seed):
    rng = np.random.default_rng(seed)
    rms = np.sqrt(np.mean(x[~np.isnan(f0s)] ** 2))
    return x + rng.standard_normal(len(x)) * rms * 10 ** (-snr / 20)


# ---------- render ----------

def render(out, x, truth_f, yin_f, pyin_f, fps, title):
    Wd, H, pad = 1200, 600, 50
    strip = 96                      # voicing strips at the bottom
    img = Image.new("RGB", (Wd, H), py.BG)
    d = ImageDraw.Draw(img)
    n = len(pyin_f)
    lo, hi = 45.0, 70.0 + 12

    def yof(f):
        return H - pad - strip - (py.midi(f) - lo) / (hi - lo) * (H - 2 * pad - strip)

    for m in range(48, 82, 12):
        y = yof(440 * 2 ** ((m - 69) / 12))
        d.line([(pad, y), (Wd - pad, y)], fill=(40, 42, 52))
        d.text((8, y - 6), f"C{m // 12 - 1}", fill=(110, 110, 120))
    xs = lambda k: pad + k / n * (Wd - 2 * pad)  # noqa: E731
    for k, t in enumerate(truth_f):
        if t is not None and not np.isnan(t):
            d.rectangle([xs(k), yof(t) - 4, xs(k + 1), yof(t) + 4], fill=(48, 52, 66))
    for k, f in enumerate(yin_f):
        if not np.isnan(f) and lo < py.midi(f) < hi:
            d.ellipse([xs(k) - 2, yof(f) - 2, xs(k) + 2, yof(f) + 2], fill=(235, 120, 90))
    prev = None
    for k, f in enumerate(pyin_f):
        if np.isnan(f):
            prev = None
            continue
        h = py.hue_of(f)
        col = py.rgb_hue(h, 1.0)
        p = (xs(k), yof(f))
        if prev:
            d.line([prev, p], fill=col, width=3)
        prev = p
    # voicing strips: truth, YIN, pYIN
    for row, (name, flags, col) in enumerate((
            ("truth", [t is not None and not np.isnan(t) for t in truth_f], (120, 125, 140)),
            ("YIN", [not np.isnan(f) for f in yin_f], (235, 120, 90)),
            ("pYIN", [not np.isnan(f) for f in pyin_f], (120, 220, 170)))):
        y0 = H - pad - strip + 14 + row * 24
        d.text((8, y0 + 2), name, fill=(150, 150, 160))
        for k, v in enumerate(flags):
            if v:
                d.rectangle([xs(k), y0, xs(k + 1), y0 + 14], fill=col)
    d.text((pad, 14), title, fill=(220, 220, 225))
    d.text((pad, H - 28), "grey: true pitch    orange dots: YIN    coloured line: pYIN (hue = pitch class)    strips: voiced frames", fill=(150, 150, 160))
    img.save(out)


# ---------- checks ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="pitch_pyin.png")
    a = ap.parse_args()
    bad = total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        bad += not ok
        print(("PASS " if ok else "FAIL ") + msg)

    fps = 100
    means = [float((beta_prior(m) * THRESH).sum()) for m in (0.10, 0.15, 0.20)]
    check(all(abs(beta_prior(m).sum() - 1) < 1e-12 for m in (0.1, 0.15, 0.2)) and all(abs(u - m) < 0.006 for u, m in zip(means, (0.1, 0.15, 0.2))),
          "threshold priors Beta(2, b) on s = 0.01..1.00 sum to 1 with means " + ", ".join(f"{u:.4f}" for u in means)
          + " (targets 0.10, 0.15, 0.20; the grid shifts them slightly)")

    rng = np.random.default_rng(1)
    clean = py.voice(220.0, W + TMAX, rng)
    c1 = candidates(clean, beta_prior(0.1))
    best = max(c1, key=lambda fp: fp[1])
    whitenoise = np.random.default_rng(2).standard_normal(W + TMAX)
    c2 = candidates(whitenoise, beta_prior(0.1))
    check(abs(1200 * math.log2(best[0] / 220)) < 5 and best[1] > 0.95 and sum(p for _, p in c1) <= 1 + 1e-12
          and sum(p for _, p in c2) < 0.05,
          f"stage 1: a clean 220 Hz voice gets one candidate at {best[0]:.2f} Hz with probability {best[1]:.4f} (thresholds "
          f"below its dip fall to the 0.01-weighted fallback); white noise "
          f"gets {len(c2)} candidates with total {sum(p for _, p in c2):.4f} (the rest, {1 - sum(p for _, p in c2):.4f}, says "
          "unvoiced); totals never exceed 1")

    # Viterbi against brute force on a tiny HMM
    r = np.random.default_rng(3)
    S, n = 3, 6
    lT = np.log(r.dirichlet(np.ones(S), S))
    lo = np.log(r.uniform(0.01, 1, (n, S)))
    lp = np.log(np.full(S, 1 / S))
    import itertools
    best_bf = max(itertools.product(range(S), repeat=n),
                  key=lambda p: lp[p[0]] + lo[0, p[0]] + sum(lT[p[i - 1], p[i]] + lo[i, p[i]] for i in range(1, n)))
    check(tuple(viterbi(lo, lT, lp)) == best_bf, f"Viterbi equals brute force over all {S ** n} paths of a random 3-state HMM")

    x, f0s = py.melody()
    n = int(len(x) / SR * fps)
    truth = truth_frames(f0s, n, fps)
    logT = transition_log()
    t0 = time.time()
    p_clean, _ = pyin(x, fps, logT=logT)
    dt = time.time() - t0
    y_clean = yin_track(x, fps)
    sp, sy = score(p_clean, truth), score(y_clean, truth)
    check(sp["gross"] < 0.02 and abs(sp["gross"] - sy["gross"]) < 0.01 and sp["recall"] > 0.95 and sp["false_alarm"] < 0.05,
          f"clean melody ({sp['voiced_frames']} voiced frames at {fps} fps): pYIN gross errors (> 50 cents) "
          f"{100 * sp['gross']:.1f}%, voicing recall {100 * sp['recall']:.1f}%, false alarms on breaths and rests "
          f"{100 * sp['false_alarm']:.1f}%; YIN (threshold 0.1, voiced when d' < 0.25) {100 * sy['gross']:.1f}% / "
          f"{100 * sy['recall']:.1f}% / {100 * sy['false_alarm']:.1f}%: about the same accuracy")

    def switches(e):
        v = ~np.isnan(np.asarray(e, float))
        return int(np.sum(v[1:] != v[:-1]))
    tv = np.array([t is not None and not np.isnan(t) for t in truth])
    true_sw = int(np.sum(tv[1:] != tv[:-1]))
    rows = []
    for snr in (20, 15, 10):
        xn = noisy(x, f0s, snr, 10 + snr)
        pn, _ = pyin(xn, fps, logT=logT)
        yn = yin_track(xn, fps)
        rows.append((snr, score(pn, truth), score(yn, truth), xn, pn, yn, switches(pn), switches(yn)))
    check(all(abs(p["gross"] - y["gross"]) < 0.015 and ps <= true_sw + 2 and ys > 2 * ps for _, p, y, _, _, _, ps, ys in rows),
          "white noise added to the melody (20 / 15 / 10 dB SNR): pYIN vs YIN gross errors "
          + " / ".join(f"{100 * p['gross']:.1f}% vs {100 * y['gross']:.1f}%" for _, p, y, *_ in rows)
          + ", voicing recall " + " / ".join(f"{100 * p['recall']:.0f}% vs {100 * y['recall']:.0f}%" for _, p, y, *_ in rows)
          + f"; voiced/unvoiced switches " + " / ".join(f"{ps} vs {ys}" for *_, ps, ys in rows)
          + f" (the truth has {true_sw}): errors stay near 1% for both, but the HMM keeps the flag steady where YIN's threshold "
          "flickers; pYIN's few errors are the first frames of a note, where the analysis window spans the 60 ms glide")
    p01 = score(pyin(rows[2][3], fps, prior_mean=0.1, logT=logT)[0], truth)
    check(p01["recall"] < rows[2][1]["recall"] - 0.3,
          f"prior matters in noise: at 10 dB the mean-0.10 prior voices {100 * p01['recall']:.0f}% of the sung frames, the "
          f"mean-0.20 prior {100 * rows[2][1]['recall']:.0f}% (unvoiced states get 0.5 x the probability no candidate takes)")

    # the 60 -> 72 leap: one octave in one note change; the HMM moves at most 25 bins (2.5 semitones) a frame
    leap_k = None
    for k in range(1, n):
        a0, b0 = truth[k - 1], truth[k]
        if isinstance(a0, float) and isinstance(b0, float) and not np.isnan(a0) and not np.isnan(b0) and b0 / a0 > 1.8:
            leap_k = k
            break
    if leap_k is None:
        # the leap sits inside a glide: find the first frame where truth is near 523 Hz after a ~262 Hz note
        idx = [k for k, t in enumerate(truth) if isinstance(t, float) and not np.isnan(t) and abs(py.midi(t) - 72) < 0.5]
        leap_k = idx[0] if idx else None
    lag = None
    if leap_k is not None:
        for k in range(leap_k, min(n, leap_k + 40)):
            if not np.isnan(p_clean[k]) and abs(py.midi(p_clean[k]) - py.midi(truth[k] if truth[k] else 523.25)) < 0.5:
                lag = k - leap_k
                break
    check(lag is not None and lag <= 10,
          f"the octave leap C4 -> C5 (60 -> 72, with a 60 ms glide): pYIN is on the new note {lag} frames after the truth "
          f"first sits there ({fps} fps); the transition limit of 2.5 semitones a frame does not hold it back for long here")

    check(dt < 60, f"pYIN on {len(x) / SR:.1f} s of audio at {fps} fps in {dt:.1f} s (NumPy; Viterbi over 960 states)")

    snr, p, y, xn, pn, yn, ps, ys = rows[1]
    render(a.out, xn, truth, yn, pn, fps,
           f"melody + white noise at {snr} dB: voiced/unvoiced switches YIN {ys}, pYIN {ps} (truth {true_sw}); "
           f"gross errors YIN {100 * y['gross']:.1f}%, pYIN {100 * p['gross']:.1f}%")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
