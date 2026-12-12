"""Smoothing a noisy sensor (e.g. an ultrasonic distance or a pot) before it drives visuals:
raw vs EMA vs 1-euro filter on a synthetic signal with still parts and fast moves, plus hysteresis
for a presence trigger. Prints jitter (still part) and lag (moving part) and plots them."""
import argparse, sys, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import EMA, OneEuro, Hysteresis

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/sensor_smoothing.png'); a = ap.parse_args()
rate = 60.0; n = 600; t = np.arange(n) / rate
truth = np.where(t < 3, 80.0, np.where(t < 4, 80 - 60 * (t - 3), np.where(t < 7, 20.0, 20 + 50 * (t - 7))))
truth = np.minimum(truth, 80.0)
noisy = truth + np.random.default_rng(3).normal(0, 2.5, n)

ema = EMA(0.08); one = OneEuro(rate, min_cutoff=0.5, beta=0.02)
fe = np.array([ema(v) for v in noisy]); fo = np.array([one(v) for v in noisy])
still = (t > 1) & (t < 3) | (t > 5) & (t < 7)
moving = (t > 3.1) & (t < 4) | (t > 7.1) & (t < 8)
def stats(f): return np.std(f[still] - truth[still]), np.mean(np.abs(f[moving] - truth[moving]))
for name, f in [('raw', noisy), ('ema a=0.08', fe), ('1-euro', fo)]:
    j, l = stats(f); print(f'{name:11s} jitter(still) {j:5.2f}  error(moving) {l:5.2f}')
jr, _ = stats(noisy); je, le = stats(fe); jo, lo = stats(fo)
assert jo < jr / 3 and lo < le, 'the 1-euro filter should cut jitter and lag less than a heavy EMA'

# presence trigger at 50 cm: count state changes with a bare threshold vs hysteresis (on<45, off>55)
bare = noisy < 50; flips_bare = int(np.sum(bare[1:] != bare[:-1]))
noisy2 = 50 + np.random.default_rng(4).normal(0, 3, n)          # someone hovering at the threshold
hy = Hysteresis(on=-45, off=-55)                                  # negate: "on" when distance < 45
st = np.array([hy(-v) for v in noisy2]); b2 = noisy2 < 50
f_b, f_h = int(np.sum(b2[1:] != b2[:-1])), int(np.sum(st[1:] != st[:-1]))
print(f'hovering at the threshold: bare threshold toggles {f_b} times, hysteresis {f_h} times')
assert f_h < f_b / 10

W, H = 1200, 500; img = Image.new('RGB', (W, H), (250, 250, 247)); d = ImageDraw.Draw(img)
sx = lambda i: 20 + i * (W - 40) / n; sy = lambda v: H - 30 - (v - 0) * (H - 60) / 100
for v in (20, 50, 80): d.line([20, sy(v), W - 20, sy(v)], fill=(225, 225, 220))
for arr, col, w in [(noisy, (190, 190, 190), 1), (truth, (40, 40, 40), 1), (fe, (230, 120, 40), 3), (fo, (30, 110, 200), 3)]:
    d.line([(sx(i), sy(v)) for i, v in enumerate(arr)], fill=col, width=w)
for i, (lab, col) in enumerate([('raw', (170, 170, 170)), ('truth', (40, 40, 40)), ('EMA', (230, 120, 40)), ('1-euro', (30, 110, 200))]):
    d.rectangle([30 + 110 * i, 14, 50 + 110 * i, 24], fill=col); d.text((56 + 110 * i, 12), lab, fill=(40, 40, 40))
img.save(a.out); print('wrote', a.out)
