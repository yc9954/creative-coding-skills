#!/usr/bin/env python3
"""Make a synthetic 'camera' clip with KNOWN ground truth, to test tracking without a webcam.

Usage: make_synthetic_video.py out.avi truth.csv [--frames 180] [--seed 3]
- 640x360 @ 30 fps, MJPG (compression artefacts like a real USB cam)
- static textured background + per-frame sensor noise (sigma 6) + global brightness flicker (+-4 %)
- frames 0..29: empty scene (background model warm-up, like an installation booting before visitors)
- frames 30..: a 'visitor' blob (radius 26 px, textured) moving on a Lissajous path, with a soft shadow
truth.csv: frame, present, x, y (blob centre in pixels)
"""
import argparse, csv, math
import cv2
import numpy as np

W, H, FPS, R = 640, 360, 30, 26


def background(rng):
    lum = rng.normal(0, 1, (H // 12, W // 12, 1)).astype(np.float32)        # floor/wall texture
    col = rng.normal(0, 0.25, (H // 12, W // 12, 3)).astype(np.float32)     # mild colour variation
    base = cv2.resize(lum + col, (W, H), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    grad = (70 + 70 * xx / W + 30 * yy / H)[..., None] * np.float32([1.0, 1.02, 1.08])
    return np.clip(grad + 18 * base, 0, 255)


def path(i):
    t = (i - 30) / FPS
    return W / 2 + 230 * math.sin(0.9 * t), H / 2 + 120 * math.sin(1.7 * t + 0.6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("truth")
    ap.add_argument("--frames", type=int, default=180); ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    bg = background(rng)
    tex = rng.normal(0, 25, (2 * R + 1, 2 * R + 1, 3)).astype(np.float32)   # clothing texture
    vw = cv2.VideoWriter(a.video, cv2.VideoWriter_fourcc(*"MJPG"), FPS, (W, H))
    if not vw.isOpened():
        raise SystemExit("VideoWriter(MJPG) failed to open")
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    disk = (xx ** 2 + yy ** 2) <= R * R
    rows = []
    for i in range(a.frames):
        f = bg * (1 + 0.04 * math.sin(i * 0.7))                              # lighting flicker
        present = i >= 30
        if present:
            x, y = path(i); cx, cy = int(round(x)), int(round(y))
            sx, sy = cx + 10, cy + 12                                         # soft shadow
            sh = np.zeros((H, W), np.float32)
            cv2.circle(sh, (sx, sy), R, 1.0, -1); sh = cv2.GaussianBlur(sh, (31, 31), 0)
            f = f * (1 - 0.25 * sh[..., None])
            # sub-pixel placement: render the disc at integer centre, then shift by the fraction
            patch = np.zeros_like(f); m = np.zeros((H, W), np.float32)
            ys, xs = slice(cy - R, cy + R + 1), slice(cx - R, cx + R + 1)
            patch[ys, xs][disk] = (np.array([40, 60, 200], np.float32) + tex)[disk]
            m[ys, xs][disk] = 1
            M = np.float32([[1, 0, x - cx], [0, 1, y - cy]])
            patch = cv2.warpAffine(patch, M, (W, H)); m = cv2.warpAffine(m, M, (W, H))[..., None]
            f = f * (1 - m) + patch
            rows.append((i, 1, f"{x:.3f}", f"{y:.3f}"))
        else:
            rows.append((i, 0, "", ""))
        f = f + rng.normal(0, 6, f.shape)                                     # sensor noise
        vw.write(np.clip(f, 0, 255).astype(np.uint8))
    vw.release()
    with open(a.truth, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["frame", "present", "x", "y"]); w.writerows(rows)
    print(f"wrote {a.video} ({a.frames} frames {W}x{H}) and {a.truth}")


if __name__ == "__main__":
    main()
