#!/usr/bin/env python3
"""Independent numpy cross-check of GPU results dumped by the examples (--dump DIR).
Usage: check_numpy.py DIR   (checks every dump it finds; exit 1 on mismatch, 2 if nothing found)
  life_init.u32 + life_final.u32 (+ life_meta.txt "N STEPS"): Game of Life with np.roll (toroidal)
  scan_in.u32 + scan_out.u32: inclusive prefix sum == np.cumsum (uint32 wrap-around)"""
import os, sys
import numpy as np

d = sys.argv[1]; found = bad = 0
p = lambda n: os.path.join(d, n)
if os.path.exists(p('life_init.u32')):
    found += 1
    n, steps = map(int, open(p('life_meta.txt')).read().split())
    a = np.fromfile(p('life_init.u32'), dtype='<u4').reshape(n, n)
    gpu = np.fromfile(p('life_final.u32'), dtype='<u4').reshape(n, n)
    for _ in range(steps):
        nb = sum(np.roll(np.roll(a, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        a = ((nb == 3) | ((a == 1) & (nb == 2))).astype('<u4')
    diff = int((a != gpu).sum()); bad += diff != 0
    print(f"numpy life {n}x{n} x{steps}: differing cells = {diff}, alive = {int(gpu.sum())}")
if os.path.exists(p('scan_in.u32')):
    found += 1
    x = np.fromfile(p('scan_in.u32'), dtype='<u4'); y = np.fromfile(p('scan_out.u32'), dtype='<u4')
    ref = np.cumsum(x, dtype=np.uint32)
    diff = int((ref != y).sum()); bad += diff != 0
    print(f"numpy cumsum n={x.size}: differing = {diff}, last = {int(y[-1])} (ref {int(ref[-1])})")
if not found:
    print('no dumps found in', d); sys.exit(2)
sys.exit(1 if bad else 0)
