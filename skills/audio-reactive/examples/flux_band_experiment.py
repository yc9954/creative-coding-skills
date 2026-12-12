#!/usr/bin/env python3
"""Reproduce the 'detect kicks on the attack band' finding in references/feature-math.md.

Usage: flux_band_experiment.py test.wav truth.json
For each (band, log constant C) prints min(kick flux peak) / max(flux away from kicks).
> 1 means a single global threshold could separate every kick from every non-kick frame.
"""
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import features as F

x, sr = F.load_wav(sys.argv[1]); kicks = json.load(open(sys.argv[2]))["kicks"]; fps, n_fft = 30, 2048
mags, _ = F.frame_spectra(x, sr, fps, n_fft)
t = np.arange(len(mags)) / fps
near = np.array([min(abs(k - tt) for k in kicks) < 0.04 for tt in t])
print("band_hz    C      min_kick  max_nonkick  ratio")
for lo, hi in ((30, 150), (40, 120), (70, 160), (100, 200)):
    for c in (10, 100, 1000):
        fl = F.spectral_flux(mags, sr, n_fft, lo, hi, c)
        kp = min(fl[np.abs(t - k) < 0.04].max() for k in kicks if k > 0)   # skip t=0 (no previous frame)
        bg = fl[~near].max()
        print(f"{lo:>3}-{hi:<4} {c:>6} {kp:9.3f} {bg:11.3f} {kp / bg:6.2f}")
