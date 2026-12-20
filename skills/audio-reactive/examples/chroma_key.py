#!/usr/bin/env python3
"""Harmony for visuals: a chromagram (energy per pitch class), the song's key with the Krumhansl-Schmuckler method,
chord labels per frame, and a colour that follows the harmony (pitch classes placed on the circle of fifths).
Writes a per-frame CSV (time, 12 chroma values, chord, hue, strength) like features.py, for a renderer to read.

Chromagram, from the FMP notebook "Log-Frequency Spectrogram and Chromagram" (Zalkow and Mueller): pitch p has
centre F(p) = 440 * 2^((p - 69)/12); FFT bin k belongs to p when F(p - 0.5) <= k Fs/N < F(p + 0.5); pool |X|^2
over those bins into Y_LF(n, p), p = 0..127, then sum pitches with the same p mod 12 (C = 0). Low pitches get one
bin or none (with Fs 22050 and N 4096, P(40) = [15] and P(39) is empty).

Key, from the Krumhansl-Kessler probe-tone profiles (major 6.35 2.23 3.48 2.33 4.38 4.09 2.52 5.19 2.39 3.66 2.29
2.88, minor 6.33 2.68 3.52 5.38 2.60 3.53 2.54 4.75 3.98 2.69 3.34 3.17, from the tonic; values as listed by the
AMADS key-profile docs and an Oswego course page): correlate the pitch-class vector with the profile rotated to
each of the 24 keys and take the best. The course page works a melody (C 3, D 1.5, E 2.5, F 3.5, G 1.5, A 2,
Bb 1 beats) to F major 0.873, C major 0.786, A minor 0.699, D minor 0.602, F minor 0.394.

Findings recorded by the checks (ours): the profiles' nearest neighbours of C major are A minor (0.650), then F and
G major (0.591); on synthetic I-IV-V progressions in all 24 keys the misses are dominant-key confusions; log
compressing the chroma before summing makes key finding worse here; placing pitch classes on the circle of fifths
instead of the chromatic circle makes every major and minor triad a tighter colour cluster.

numpy + Pillow + the standard library.

  python3 chroma_key.py --out chroma_key.png --csv chroma.csv --wav progression.wav

No code copied; written fresh from the descriptions above.
"""
import argparse
import colorsys
import csv
import math
import os
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

SR = 22050
N = 4096
FPS = 30
HOP = SR // FPS               # 735 samples: one chroma frame per video frame
BG = (14, 15, 20)
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
KK_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KK_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def f_pitch(p):
    return 440.0 * 2 ** ((p - 69) / 12)


def bin_pitches(sr=SR, n=N):
    """MIDI pitch of each FFT bin (or -1), following P(p) = {k : F(p - 0.5) <= F_coef(k) < F(p + 0.5)}."""
    fk = np.arange(n // 2 + 1) * sr / n
    out = np.full(len(fk), -1)
    for p in range(128):
        out[(fk >= f_pitch(p - 0.5)) & (fk < f_pitch(p + 0.5))] = p
    return out


BINP = bin_pitches()


def chromagram(x, hop=HOP):
    win = np.hanning(N)
    m = BINP >= 0
    frames = []
    for s in range(0, len(x) - N + 1, hop):
        P = np.abs(np.fft.rfft(x[s:s + N] * win)) ** 2
        c = np.zeros(12)
        np.add.at(c, BINP[m] % 12, P[m])
        frames.append(c)
    return np.array(frames)


def key_scores(v):
    """Pearson correlation with the 24 rotated profiles: indices 0-11 major (C..B), 12-23 minor."""
    v = np.asarray(v, float)
    return np.array([np.corrcoef(v, np.roll(KK_MAJOR, t))[0, 1] for t in range(12)]
                    + [np.corrcoef(v, np.roll(KK_MINOR, t))[0, 1] for t in range(12)])


def key_name(i):
    return NAMES[i % 12] + (" minor" if i >= 12 else " major")


def chord_templates():
    """24 binary triads (major then minor), unit length."""
    T = []
    for q in ((0, 4, 7), (0, 3, 7)):
        for r in range(12):
            t = np.zeros(12)
            t[[(r + i) % 12 for i in q]] = 1
            T.append(t / np.linalg.norm(t))
    return np.array(T)


TEMPL = chord_templates()


def chord_of(c):
    n = np.linalg.norm(c)
    if n == 0:
        return None
    return int(np.argmax(TEMPL @ (c / n)))


def chord_label(i):
    return NAMES[i % 12] + ("m" if i >= 12 else "")


def fifths_angle(pc):
    return 2 * math.pi * ((7 * pc) % 12) / 12


def chroma_colour(c, circle="fifths"):
    """Circular mean of the chroma on a hue wheel: hue = angle, strength = resultant length (0 flat .. 1 one class)."""
    c = np.asarray(c, float)
    if c.sum() == 0:
        return 0.0, 0.0
    ang = np.array([fifths_angle(i) if circle == "fifths" else 2 * math.pi * i / 12 for i in range(12)])
    z = np.sum(c * np.exp(1j * ang)) / c.sum()
    return (np.angle(z) / (2 * math.pi)) % 1.0, float(abs(z))


# ---------- test music ----------

MAJOR_PROG = [(0, 4, 7), (5, 9, 0), (7, 11, 2), (0, 4, 7), (9, 0, 4), (2, 5, 9), (7, 11, 2), (0, 4, 7)]
MINOR_PROG = [(0, 3, 7), (5, 8, 0), (7, 11, 2), (0, 3, 7), (8, 0, 3), (5, 8, 0), (7, 11, 2), (0, 3, 7)]


def tone(midi, n, rng, harmonics):
    t = np.arange(n) / SR
    f = f_pitch(midi)
    y = np.zeros(n)
    for h in range(1, harmonics + 1):
        if h * f < SR / 2:
            y += np.sin(2 * np.pi * h * f * t + rng.uniform(0, 2 * np.pi)) / h
    return y


def progression(tonic, minor, rng, harmonics=8, dur=1.0):
    """I IV V I vi ii V I (major) or i iv V i VI iv V i (harmonic minor): bass on the root, random octaves above.
    Returns the signal and the true chord index (0-23) per sample."""
    n = int(dur * SR)
    env = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.02 * SR))
    sig, lab = [], []
    for ch in (MINOR_PROG if minor else MAJOR_PROG):
        root = (tonic + ch[0]) % 12
        y = 0.8 * tone(36 + root, n, rng, harmonics)
        for pc in ch:
            y += tone(48 + (tonic + pc) % 12 + 12 * int(rng.integers(0, 2)), n, rng, harmonics)
        sig.append(y * env)
        third = (ch[1] - ch[0]) % 12
        lab.append(np.full(n, root + (12 if third == 3 else 0)))
    return np.concatenate(sig), np.concatenate(lab)


# ---------- output ----------

def write_wav(path, x):
    y = np.clip(x / np.abs(x).max() * 0.9, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
    return y


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        q = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    return q.astype(float) / 32767, sr


def rgb(h, s=0.7, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return int(r * 255), int(g * 255), int(b * 255)


def render(out, C, chords, truth, scores, size=230):
    W_, H_ = 1000, 340
    im = Image.new("RGB", (W_, H_), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Chroma -> chords and key -> colour: pitch classes on the circle of fifths, so consonant notes blend",
            fill=(200, 200, 210))

    ox = 20
    Cn = C / np.maximum(C.max(1, keepdims=True), 1e-12)
    img = np.zeros((12, len(C), 3))
    for i in range(12):
        col = np.array(rgb(fifths_angle(i) / (2 * math.pi)), float)
        img[11 - i] = np.array(BG, float) * (1 - Cn[:, i, None]) + col * Cn[:, i, None]
    im.paste(Image.fromarray(img.astype(np.uint8)).resize((size, size), Image.NEAREST), (ox, 40))
    dr.text((ox, 284), "chromagram (C bottom .. B top), 8 s", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    n = len(chords)
    for k in range(n):
        x0 = ox + 4 + k / n * (size - 8)
        x1 = ox + 4 + (k + 1) / n * (size - 8)
        for row, lab, y0 in ((0, truth[k], 60), (1, chords[k], 150)):
            if lab is None:
                continue
            h = fifths_angle(lab % 12) / (2 * math.pi)
            dr.rectangle([x0, y0, x1, y0 + 70], fill=rgb(h, 0.55 if lab >= 12 else 0.8, 0.75 if lab >= 12 else 1.0))
    dr.text((ox + 6, 44), "true chords", fill=(170, 170, 180))
    dr.text((ox + 6, 134), "template match per frame", fill=(170, 170, 180))
    dr.text((ox, 284), "chords as colour (dimmer = minor)", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    bw = (size - 12) / 24
    lo, hi = -0.8, 1.0
    zero = 40 + size - 6 - (0 - lo) / (hi - lo) * (size - 20)
    best = int(np.argmax(scores))
    for i, s in enumerate(scores):
        x0 = ox + 6 + i * bw
        y1 = 40 + size - 6 - (s - lo) / (hi - lo) * (size - 20)
        col = rgb(fifths_angle(i % 12) / (2 * math.pi), 0.6, 1.0 if i == best else 0.55)
        dr.rectangle([x0, min(y1, zero), x0 + bw - 2, max(y1, zero)], fill=col)
    dr.line([(ox, zero), (ox + size, zero)], fill=(80, 80, 90))
    dr.text((ox + 6, 44), "majors C..B | minors C..B", fill=(170, 170, 180))
    dr.text((ox, 284), "key correlation, best: " + key_name(best), fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    cx, cy = ox + size / 2, 40 + size / 2
    for i in range(12):
        a = fifths_angle(i) - math.pi / 2
        dr.ellipse([cx + 98 * math.cos(a) - 9, cy + 98 * math.sin(a) - 9, cx + 98 * math.cos(a) + 9, cy + 98 * math.sin(a) + 9],
                   fill=rgb(fifths_angle(i) / (2 * math.pi), 0.7, 0.8))
        dr.text((cx + 98 * math.cos(a) - 5, cy + 98 * math.sin(a) - 6), NAMES[i], fill=(10, 10, 14))
    prev = None
    for k, c in enumerate(C):
        h, r = chroma_colour(c)
        a = 2 * math.pi * h - math.pi / 2
        p = (cx + 80 * r * math.cos(a), cy + 80 * r * math.sin(a))
        if prev is not None:
            dr.line([prev, p], fill=rgb(h, 0.5, 0.9))
        prev = p
    dr.text((ox, 284), "frame colour = circular mean on fifths", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="chroma_key.png")
    ap.add_argument("--csv", help="write per-frame chroma, chord and colour of the test progression here")
    ap.add_argument("--wav", help="write the test progression (A minor) here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    sets = {p: list(np.nonzero(BINP == p)[0]) for p in (76, 64, 52, 40, 39)}
    want = {76: list(range(119, 127)), 64: list(range(60, 64)), 52: [30, 31], 40: [15], 39: []}
    check(sets == want, "pitch bands at Fs 22050, N 4096 match the FMP notebook: P(76) = 119..126, P(64) = 60..63, "
          "P(52) = [30, 31], P(40) = [15], P(39) empty (low notes need a longer window)")

    rng = np.random.default_rng(0)
    t = np.arange(N) / SR
    peaks = []
    for m in (45, 57, 69, 81, 60, 67, 74):
        c = chromagram(np.sin(2 * np.pi * f_pitch(m) * t))[0]
        peaks.append((m, int(np.argmax(c)), c.max() / c.sum()))
    m = BINP >= 0
    x = rng.standard_normal(N)
    P = np.abs(np.fft.rfft(x * np.hanning(N))) ** 2
    cons = abs(chromagram(x)[0].sum() - P[m].sum()) / P[m].sum()
    check(all(pc == mm % 12 for mm, pc, _ in peaks) and min(s for *_, s in peaks) > 0.9 and cons < 1e-12,
          "a sine at A2, A3, A4, A5 (and C4, G4, D5) lands in its own pitch class with "
          f"{100 * min(s for *_, s in peaks):.1f}%+ of the energy, whatever the octave; chroma keeps all pooled power ({cons:.0e})")

    v = np.zeros(12)
    for pc, d in ((0, 3), (2, 1.5), (4, 2.5), (5, 3.5), (7, 1.5), (9, 2), (10, 1)):
        v[pc] = d
    s = key_scores(v)
    top = [(key_name(i), round(float(s[i]), 3)) for i in np.argsort(s)[::-1][:5]]
    want = [("F major", 0.873), ("C major", 0.786), ("A minor", 0.699), ("D minor", 0.602), ("F minor", 0.394)]
    check(top == want, "Krumhansl-Schmuckler on the course page's melody reproduces its ranking exactly: "
          + ", ".join(f"{k} {r:.3f}" for k, r in top))

    cm = key_scores(KK_MAJOR)
    near = [(key_name(i), round(float(cm[i]), 3)) for i in np.argsort(cm)[::-1][1:6]]
    check(near[0] == ("A minor", 0.65) and {near[1][0], near[2][0]} == {"F major", "G major"} and abs(near[1][1] - 0.591) < 1e-3,
          "in profile space C major's nearest keys are " + ", ".join(f"{k} {r:.3f}" for k, r in near)
          + " (relative minor, then the two neighbouring majors): the confusions to expect")

    res = {}
    for harm in (1, 8):
        for comp in ("power", "log"):
            ok = 0
            errs = {}
            for seed in range(3):
                rr = np.random.default_rng(seed)
                for minor in (0, 1):
                    for tonic in range(12):
                        C = chromagram(progression(tonic, minor, rr, harm)[0])
                        if comp == "log":
                            C = np.log1p(100 * C / C.max())
                        est = int(np.argmax(key_scores(C.sum(0))))
                        truth = tonic + 12 * minor
                        ok += est == truth
                        if est != truth:
                            rel = (est % 12 - truth % 12) % 12
                            kind = "dominant" if rel == 7 and est // 12 == 0 else ("subdominant" if rel == 5 else "other")
                            errs[kind] = errs.get(kind, 0) + 1
            res[(harm, comp)] = (ok, errs)
    p8 = res[(8, "power")]
    check(res[(1, "power")][0] >= 70 and p8[0] >= 66 and res[(8, "log")][0] < p8[0] and set(p8[1]) <= {"dominant", "subdominant"},
          "key of I-IV-V progressions in all 24 keys x 3 voicings (72 songs): "
          + ", ".join(f"{'sines' if h == 1 else '8 harmonics'} {comp} {ok}/72" + (f" ({', '.join(f'{v} {k}' for k, v in e.items())})" if e else "")
                      for (h, comp), (ok, e) in res.items())
          + ". Misses go to the neighbouring key a fifth away; log compression (log(1 + 100 c)) hurts")

    xs, lab = progression(9, 1, np.random.default_rng(4))
    C = chromagram(xs)
    chords = [chord_of(c) for c in C]
    truth = [int(lab[s + N // 2]) for s in range(0, len(xs) - N + 1, HOP)]
    acc = np.mean([c == tr for c, tr in zip(chords, truth)])
    inner = [c == tr for k, (c, tr) in enumerate(zip(chords, truth)) if abs(((k * HOP + N / 2) / SR) - round((k * HOP + N / 2) / SR)) > N / SR / 2]
    check(acc > 0.85 and np.mean(inner) > 0.98,
          f"chords of A minor i-iv-V-i-VI-iv-V-i by triad templates at 30 fps: {100 * acc:.1f}% of {len(chords)} frames, "
          f"{100 * np.mean(inner):.1f}% of the frames whose window does not straddle a change (truth taken at the window centre)")

    R = []
    for q in ((0, 4, 7), (0, 3, 7)):
        for r in range(12):
            c = np.zeros(12)
            c[[(r + i) % 12 for i in q]] = 1
            R.append((chroma_colour(c, "fifths")[1], chroma_colour(c, "chromatic")[1]))
    R = np.array(R)
    hC = chroma_colour(np.eye(12)[0] + np.eye(12)[4] + np.eye(12)[7])[0]
    check(np.all(R[:, 0] > R[:, 1] + 0.3),
          f"colour from chroma: every major and minor triad is a tighter cluster on the circle of fifths (resultant {R[:, 0].min():.3f}) "
          f"than on the chromatic circle ({R[:, 1].max():.3f}), so a C major chord gets one clear hue ({360 * hC:.0f} deg on a wheel where C is 0 and G is 30)")

    tmp = tempfile.mkdtemp()
    cp = a.csv or os.path.join(tmp, "c.csv")
    with open(cp, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time"] + [f"chroma_{n}" for n in NAMES] + ["chord", "hue", "strength"])
        for k, c in enumerate(C):
            h, r = chroma_colour(c)
            cn = c / max(c.max(), 1e-12)
            w.writerow([f"{(k * HOP + N / 2) / SR:.4f}"] + [f"{v:.4f}" for v in cn] + [chord_label(chords[k]), f"{h:.4f}", f"{r:.4f}"])
    with open(cp) as fh:
        back = list(csv.DictReader(fh))
    check(len(back) == len(C) and all(back[k]["chord"] == chord_label(chords[k]) for k in range(len(C)))
          and abs(float(back[1]["time"]) - float(back[0]["time"]) - 1 / FPS) < 1e-4,
          f"CSV for a renderer: {len(back)} rows 1/{FPS} s apart (time at the window centre), 12 chroma columns scaled to the frame "
          "maximum, chord label, hue and strength")

    wp = a.wav or os.path.join(tmp, "p.wav")
    yv = write_wav(wp, xs)
    bw, sr = read_wav(wp)
    C2 = chromagram(bw)
    same = np.mean([chord_of(c) == d for c, d in zip(C2, chords)])
    k2 = key_name(int(np.argmax(key_scores(C2.sum(0)))))
    check(sr == SR and np.abs(bw - yv).max() <= 0.5 / 32767 + 1e-12 and same == 1.0 and k2 == "A minor",
          f"16-bit WAV round trip of the A minor progression: same chords on every frame, key {k2}")

    scores = key_scores(C.sum(0))
    A = np.asarray(render(a.out, C, chords, truth, scores), float)
    B = np.asarray(render(os.path.join(tmp, "b.png"), C, chords, truth, scores), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
