#!/usr/bin/env python3
"""Synthesise a test track with a KNOWN kick pattern, so onset detection can be scored.

Usage: make_test_wav.py out.wav truth.json [--bpm 120] [--bars 8] [--seed 7]

Contents (mono, 44.1 kHz, 16-bit):
  kick   : pitch-swept sine 150->48 Hz on every beat + an extra kick on the "and" of beat 4
           in every 2nd bar; velocity varies 0.45..1.0 (tests the adaptive threshold)
  snare  : noise burst + 190 Hz body on beats 2 and 4 (mid band, must NOT count as kicks)
  hats   : high-passed noise ticks on every 8th note (treble band)
  drone  : sustained 55 Hz sub with slow LFO (steady bass energy, no onsets: defeats naive
           "bass level > x" detectors, but not spectral flux)
truth.json lists kick times (s), bpm, duration.
"""
import argparse, json, wave
import numpy as np

SR = 44100


def kick(rng, vel):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 48 + (150 - 48) * np.exp(-t / 0.035)            # pitch sweep
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t / 0.12) * np.minimum(1, t / 0.002)   # 2 ms attack, avoids a click
    return vel * np.sin(phase) * env


def snare(rng):
    n = int(0.2 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = noise - np.convolve(noise, np.ones(8) / 8, mode="same")   # crude high-pass
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.04)
    return 0.35 * (0.6 * noise * np.exp(-t / 0.06) + 0.5 * body)


def hat(rng):
    n = int(0.05 * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n); x = np.diff(np.diff(x, prepend=0), prepend=0)  # 2nd diff = HPF
    return 0.06 * x * np.exp(-t / 0.012)


def add(buf, sig, t0):
    i = int(round(t0 * SR)); j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav"); ap.add_argument("truth")
    ap.add_argument("--bpm", type=float, default=120); ap.add_argument("--bars", type=int, default=8)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    beat = 60.0 / a.bpm
    dur = a.bars * 4 * beat + 0.5
    buf = np.zeros(int(dur * SR))
    t = np.arange(len(buf)) / SR
    buf += 0.18 * np.sin(2 * np.pi * 55 * t) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.25 * t))  # drone

    kicks = []
    for bar in range(a.bars):
        for b in range(4):
            tb = (bar * 4 + b) * beat
            kicks.append(tb)
            if b in (1, 3):
                add(buf, snare(rng), tb)
        if bar % 2 == 1:
            kicks.append((bar * 4 + 3.5) * beat)              # syncopated extra kick
        for e in range(8):
            add(buf, hat(rng), (bar * 4 + e * 0.5) * beat)
    kicks.sort()
    for k in kicks:
        add(buf, kick(rng, rng.uniform(0.45, 1.0)), k)

    buf += 0.003 * rng.standard_normal(len(buf))              # noise floor
    buf = buf / np.max(np.abs(buf)) * 0.9
    pcm = (buf * 32767).astype("<i2")
    with wave.open(a.wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    with open(a.truth, "w") as f:
        json.dump({"bpm": a.bpm, "duration": dur, "sample_rate": SR, "kicks": kicks}, f, indent=1)
    print(f"wrote {a.wav}: {dur:.2f}s, {len(kicks)} kicks at {a.bpm} BPM")


if __name__ == "__main__":
    main()
