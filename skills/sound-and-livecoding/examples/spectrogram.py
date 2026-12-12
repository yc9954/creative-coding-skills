"""Render WAV files as stacked spectrogram + waveform panels (numpy + Pillow only).

Usage: python3 spectrogram.py out.png a.wav [b.wav ...] [--fmax 8000]
Log-frequency axis (30 Hz .. fmax), 80 dB range, one panel per file. Use it to eyeball renders:
kicks are vertical bright bars at the bottom, hats are thin bars at the top, notes are horizontal lines.
"""
import argparse, wave
import numpy as np
from PIL import Image, ImageDraw


def load(path):
    with wave.open(path) as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(n), dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float64)
    x = x.reshape(-1, ch).mean(axis=1) / (2 ** (8 * sw - 1))
    return x, sr


def spectrogram(x, sr, width, height, fmax, nfft=4096, fmin=30.0):
    hop = max(1, (len(x) - nfft) // (width - 1))
    win = np.hanning(nfft)
    frames = np.stack([x[i * hop:i * hop + nfft] * win for i in range(width) if i * hop + nfft <= len(x)])
    mag = np.abs(np.fft.rfft(frames, axis=1))
    freqs = np.fft.rfftfreq(nfft, 1 / sr)
    rows = np.geomspace(fmin, fmax, height)[::-1]               # top = high frequency
    idx = np.clip(np.searchsorted(freqs, rows), 1, len(freqs) - 1)
    db = 20 * np.log10(mag[:, idx].T + 1e-9)
    db = np.clip((db - (db.max() - 80)) / 80, 0, 1)             # 80 dB window
    return db


def colour(v):                                                # dark blue -> magenta -> yellow
    r = np.clip(3 * v - 0.6, 0, 1); g = np.clip(3 * v - 1.8, 0, 1); b = np.clip(1.6 * v, 0, 1) * (1 - g)
    return (np.stack([r, g, b], -1) * 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("wavs", nargs="+")
    ap.add_argument("--fmax", type=float, default=8000); ap.add_argument("--width", type=int, default=1200)
    a = ap.parse_args()
    W, SH, WH, PAD = a.width, 220, 50, 22
    img = Image.new("RGB", (W, len(a.wavs) * (SH + WH + PAD)), (12, 12, 16))
    d = ImageDraw.Draw(img)
    for k, path in enumerate(a.wavs):
        x, sr = load(path)
        y0 = k * (SH + WH + PAD)
        d.text((6, y0 + 4), f"{path.split('/')[-1]}  {len(x) / sr:.2f} s  rms {np.sqrt(np.mean(x ** 2)):.3f}"
               f"  (log freq 30-{a.fmax:.0f} Hz)", fill=(220, 220, 220))
        spec = spectrogram(x, sr, W, SH, a.fmax)
        img.paste(Image.fromarray(colour(spec)).resize((W, SH)), (0, y0 + PAD))
        env = np.abs(x[: len(x) // W * W]).reshape(W, -1).max(axis=1)
        top = y0 + PAD + SH
        for i, v in enumerate(env):
            h = int(v / (env.max() + 1e-9) * (WH - 4) / 2)
            d.line([(i, top + WH // 2 - h), (i, top + WH // 2 + h)], fill=(120, 200, 160))
        for s in range(int(len(x) / sr) + 1):                     # one tick per second
            d.line([(s * sr / len(x) * W, top + WH - 6), (s * sr / len(x) * W, top + WH)], fill=(200, 200, 200))
    img.save(a.out)
    print(f"wrote {a.out} {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
