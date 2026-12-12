#!/usr/bin/env python3
"""Offline audio features for rendered (non-realtime) audio-reactive video.

Usage: features.py in.wav out.csv [--fps 30] [--truth truth.json] [--report report.json]

Per video frame i (time i/fps) it writes: rms, bass/mid/treble band levels, bass spectral
flux, onset (0/1, causal adaptive threshold), env (attack/release follower of bass),
*_n (auto-gained 0..1 versions), beat_phase (0..1 from estimated BPM).
The SAME maths lives in analysis.js (browser) - keep the two in sync.
"""
import argparse, csv, json, wave
import numpy as np

BANDS = {"bass": (20, 150), "mid": (150, 2000), "treble": (2000, 16000)}
FLUX_BAND = (70, 160)          # kick ATTACK region: above sub-bass drones / kick tails (see SKILL.md)
CFG = dict(fft=2048, log_c=10.0, win_s=1.0, k=1.5, delta=0.1, refractory_s=0.1, peak_s=4.0,
           attack_s=0.01, release_s=0.25, agc_s=5.0)


def load_wav(path):
    with wave.open(path) as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype={2: "<i2", 4: "<i4"}[sw])
    x = raw.reshape(-1, ch).mean(axis=1) / float(2 ** (8 * sw - 1))
    return x.astype(np.float64), sr


def frame_spectra(x, sr, fps, n_fft):
    """Hann-windowed magnitude spectrum centred on each frame time. Full-scale sine -> ~1.0."""
    w = np.hanning(n_fft); norm = 2.0 / w.sum()
    n_frames = int(len(x) / sr * fps)
    pad = np.concatenate([np.zeros(n_fft // 2), x, np.zeros(n_fft)])
    mags, rms = [], []
    for i in range(n_frames):
        c = int(round(i * sr / fps))
        seg = pad[c: c + n_fft]
        mags.append(np.abs(np.fft.rfft(seg * w))[: n_fft // 2] * norm)   # N/2 bins like AnalyserNode
        rms.append(np.sqrt(np.mean(seg ** 2)))
    return np.array(mags), np.array(rms)


def band_rms(mags, sr, n_fft, lo, hi):
    f = np.arange(n_fft // 2) * sr / n_fft
    sel = (f >= lo) & (f < hi)
    return np.sqrt(np.mean(mags[:, sel] ** 2, axis=1))


def spectral_flux(mags, sr, n_fft, lo, hi, c):
    f = np.arange(n_fft // 2) * sr / n_fft
    L = np.log1p(c * mags[:, (f >= lo) & (f < hi)])
    d = np.diff(L, axis=0, prepend=L[:1])
    return np.maximum(d, 0).sum(axis=1)                       # half-wave rectified


def pick_onsets(flux, fps, win_s, k, delta, refractory_s, peak_s):
    """Causal peak picking on flux normalised by its decaying running peak (so thresholds are 0..1):
    onset when f > median(past) + k*meanAbsDev(past) + delta, f rising, and outside the refractory time."""
    W, R = max(2, int(win_s * fps)), max(1, int(round(refractory_s * fps)))
    decay, peak = np.exp(-1 / (peak_s * fps)), 1e-9
    fn, on, last = np.zeros(len(flux)), np.zeros(len(flux), int), -10 ** 9
    for n in range(len(flux)):
        peak = max(flux[n], peak * decay); fn[n] = flux[n] / peak
        past = fn[max(0, n - W): n]
        if len(past) < 2:
            continue
        med = np.median(past)
        thr = med + k * np.mean(np.abs(past - med)) + delta
        if fn[n] > thr and fn[n] >= fn[n - 1] and n - last >= R:
            on[n], last = 1, n
    return on, fn


def follow(x, fps, attack_s, release_s):
    a_att, a_rel = 1 - np.exp(-1 / (attack_s * fps)), 1 - np.exp(-1 / (release_s * fps))
    env, y = 0.0, np.zeros(len(x))
    for i, v in enumerate(x):
        env += (v - env) * (a_att if v > env else a_rel); y[i] = env
    return y


def auto_gain(x, fps, hold_s, floor=1e-4):
    decay, peak, y = np.exp(-1 / (hold_s * fps)), floor, np.zeros(len(x))
    for i, v in enumerate(x):
        peak = max(v, peak * decay, floor); y[i] = v / peak
    return y


def estimate_bpm(flux, fps, lo=80, hi=160):
    """Autocorrelation tempo, searched in ONE octave (80-160) to avoid the x2 / x0.5 ambiguity."""
    f = flux - flux.mean()
    ac = np.correlate(f, f, mode="full")[len(f) - 1:]
    lags = np.arange(int(fps * 60 / hi), int(fps * 60 / lo) + 1)
    i = int(np.argmax(ac[lags])); L = lags[i]
    if 0 < i < len(lags) - 1:                                  # parabolic refinement
        y0, y1, y2 = ac[L - 1], ac[L], ac[L + 1]
        L = L + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
    return 60.0 * fps / L


def beat_phase(flux, fps, bpm):
    period = fps * 60.0 / bpm; n = np.arange(len(flux))
    offs = np.linspace(0, period, 64, endpoint=False)
    score = [flux[np.round(np.arange(o, len(flux), period)).astype(int).clip(0, len(flux) - 1)].sum() for o in offs]
    return ((n - offs[int(np.argmax(score))]) / period) % 1.0


def evaluate(times, truth, tol=0.05):
    truth, used, hits, offs = sorted(truth), set(), 0, []
    for t in times:
        j = min((j for j in range(len(truth)) if j not in used), key=lambda j: abs(truth[j] - t), default=None)
        if j is not None and abs(truth[j] - t) <= tol:
            used.add(j); hits += 1; offs.append(t - truth[j])
    p, r = hits / max(1, len(times)), hits / max(1, len(truth))
    return dict(precision=p, recall=r, f1=2 * p * r / max(1e-9, p + r), hits=hits,
                detected=len(times), truth=len(truth), mean_offset_ms=1000 * float(np.mean(offs)) if offs else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav"); ap.add_argument("csv"); ap.add_argument("--fps", type=float, default=30)
    ap.add_argument("--truth"); ap.add_argument("--report")
    a = ap.parse_args(); c = CFG
    x, sr = load_wav(a.wav)
    mags, rms = frame_spectra(x, sr, a.fps, c["fft"])
    cols = {"rms": rms}
    for name, (lo, hi) in BANDS.items():
        cols[name] = band_rms(mags, sr, c["fft"], lo, hi)
    flux = spectral_flux(mags, sr, c["fft"], *FLUX_BAND, c["log_c"])
    onset, flux_n = pick_onsets(flux, a.fps, c["win_s"], c["k"], c["delta"], c["refractory_s"], c["peak_s"])
    cols.update(flux=flux_n, onset=onset, env=follow(onset * 1.0, a.fps, c["attack_s"], c["release_s"]))
    for name in BANDS:
        cols[name + "_n"] = auto_gain(follow(cols[name], a.fps, c["attack_s"], c["release_s"]), a.fps, c["agc_s"])
    bpm = estimate_bpm(flux, a.fps); cols["beat_phase"] = beat_phase(flux, a.fps, bpm)
    with open(a.csv, "w", newline="") as f:
        wr = csv.writer(f); keys = list(cols)
        wr.writerow(["frame", "time"] + keys)
        for i in range(len(rms)):
            wr.writerow([i, f"{i / a.fps:.4f}"] + [f"{float(cols[k][i]):.6g}" for k in keys])
    rep = {"frames": len(rms), "fps": a.fps, "bpm_estimate": round(bpm, 2)}
    if a.truth:
        truth = json.load(open(a.truth))
        rep.update(bpm_truth=truth["bpm"], **evaluate(list(np.nonzero(onset)[0] / a.fps), truth["kicks"]))
    print(json.dumps(rep))
    if a.report:
        json.dump(rep, open(a.report, "w"), indent=1)


if __name__ == "__main__":
    main()
