"""Glitch toolkit on a seeded RNG: (1) RGB channel offset, (2) horizontal slice displacement,
(3) a datamosh simulation: estimate block motion between two frames (8x8 block matching, like a
P-frame encoder), then keep applying those motion vectors to a frame that never gets refreshed by a
keyframe, so content smears along the motion. Checks that the channel offset can be recovered by
cross-correlation and that the moshed frame drifts from both the source and the true next frame.
Usage: python3 glitch_datamosh.py --out glitch.png
"""
import argparse
import numpy as np
from PIL import Image
from testimage import make

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="glitch_datamosh.png")
ap.add_argument("--size", type=int, default=384); ap.add_argument("--seed", type=int, default=9)
a = ap.parse_args(); rng = np.random.default_rng(a.seed)
src = np.asarray(make(a.size), np.uint8)

def channel_shift(img, dx_r=6, dx_b=-6):
    out = img.copy(); out[..., 0] = np.roll(img[..., 0], dx_r, 1); out[..., 2] = np.roll(img[..., 2], dx_b, 1); return out

def slice_shift(img, n=14, max_dx=40):
    out = img.copy(); h = img.shape[0]
    for _ in range(n):
        y = rng.integers(0, h - 4); hh = rng.integers(2, 24); out[y:y + hh] = np.roll(out[y:y + hh], rng.integers(-max_dx, max_dx), 1)
    return out

def block_motion(prev, nxt, B=8, R=6):
    """For each BxB block of nxt, the (dy, dx) in prev that matches best (SAD), search radius R."""
    p = prev.astype(np.int32).sum(-1); q = nxt.astype(np.int32).sum(-1); h, w = q.shape
    mv = np.zeros((h // B, w // B, 2), int)
    for by in range(h // B):
        for bx in range(w // B):
            y, x = by * B, bx * B; blk = q[y:y + B, x:x + B]; best = None
            for dy in range(-R, R + 1):
                for dx in range(-R, R + 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy <= h - B and 0 <= xx <= w - B:
                        sad = np.abs(p[yy:yy + B, xx:xx + B] - blk).sum()
                        if best is None or sad < best: best, mv[by, bx] = sad, (dy, dx)
    return mv

def apply_motion(frame, mv, B=8):
    out = frame.copy(); h, w = frame.shape[:2]
    for by in range(mv.shape[0]):
        for bx in range(mv.shape[1]):
            dy, dx = mv[by, bx]; y, x = by * B, bx * B
            out[y:y + B, x:x + B] = frame[np.clip(y + dy, 0, h - B):np.clip(y + dy, 0, h - B) + B, np.clip(x + dx, 0, w - B):np.clip(x + dx, 0, w - B) + B]
    return out

# "Video": the scene panning left with the letters drifting down-right; frame B is one step on.
frame_b = np.roll(np.roll(src, -3, 1), 2, 0)
mv = block_motion(src, frame_b)
mosh = src.copy()
for _ in range(14): mosh = apply_motion(mosh, mv)        # no keyframe: errors and smears accumulate
shifted = channel_shift(src)
glitched = slice_shift(shifted)

gap = np.full((a.size, 8, 3), 12, np.uint8)
Image.fromarray(np.concatenate([src, gap, glitched, gap, mosh], 1)).save(a.out)

# check 1: recover the red channel offset by circular cross-correlation of row means of gradients
def offset(c1, c2):
    g1 = np.diff(c1.astype(float), axis=1).mean(0); g2 = np.diff(c2.astype(float), axis=1).mean(0)
    xc = np.fft.ifft(np.fft.fft(g2) * np.conj(np.fft.fft(g1))).real; k = int(np.argmax(xc))
    return k if k < len(xc) // 2 else k - len(xc)
rec = offset(src[..., 0], shifted[..., 0])
d_src = float(np.abs(mosh.astype(int) - src).mean()); d_b = float(np.abs(mosh.astype(int) - frame_b).mean())
print({"example": "glitch_datamosh", "red_offset_set": 6, "red_offset_recovered": rec,
       "dominant_mv": tuple(int(v) for v in np.median(mv.reshape(-1, 2), 0)), "mosh_vs_src": round(d_src, 1), "mosh_vs_next": round(d_b, 1)})
assert rec == 6 and d_src > 2 and d_b > 2
assert tuple(np.median(mv.reshape(-1, 2), 0)) == (-2, 3), "block matching should find the pan (dy=-2, dx=+3)"
