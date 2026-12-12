#!/usr/bin/env python3
"""Dense optical flow (Farneback) for 'which way is the crowd moving' effects, checked on known motion.

Usage: optical_flow.py out_dir [--dx 3.0 --dy -2.0]
Builds two frames: static textured background + a textured 'person' patch shifted by (dx, dy) px
(sub-pixel, via warpAffine). Runs cv2.calcOpticalFlowFarneback with the OpenCV tutorial parameters,
reports median flow inside the patch vs truth and residual flow on the background, and writes
out_dir/flow.png (frame | HSV flow colour | arrows). Exit 1 if error > 0.25 px.
"""
import argparse, json, os, sys
import cv2
import numpy as np

W, H = 480, 270


def texture(rng, h, w, cell):
    t = rng.normal(0, 1, (h // cell + 2, w // cell + 2)).astype(np.float32)
    return cv2.resize(t, (w + 2 * cell, h + 2 * cell), interpolation=cv2.INTER_CUBIC)[cell:cell + h, cell:cell + w]


def flow_hsv(flow):
    mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
    hsv = np.zeros((*flow.shape[:2], 3), np.uint8)
    hsv[..., 0] = ang * 180 / np.pi / 2; hsv[..., 1] = 255
    hsv[..., 2] = cv2.normalize(mag, None, 0, 255, cv2.NORM_MINMAX)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def draw_arrows(gray, flow, step=20):
    vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    for y in range(step // 2, gray.shape[0], step):
        for x in range(step // 2, gray.shape[1], step):
            fx, fy = flow[y, x]
            if fx * fx + fy * fy > 0.25:
                cv2.arrowedLine(vis, (x, y), (int(x + 4 * fx), int(y + 4 * fy)), (0, 255, 0), 2, tipLength=0.35)
    return vis


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out")
    ap.add_argument("--dx", type=float, default=3.0); ap.add_argument("--dy", type=float, default=-2.0)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(5)
    bg = 120 + 35 * texture(rng, H, W, 6)
    person = 150 + 45 * texture(rng, H, W, 4)
    mask = np.zeros((H, W), np.float32); cv2.rectangle(mask, (180, 80), (300, 200), 1, -1)
    M = np.float32([[1, 0, a.dx], [0, 1, a.dy]])
    f0 = bg * (1 - mask) + person * mask
    mask1 = cv2.warpAffine(mask, M, (W, H)); person1 = cv2.warpAffine(person, M, (W, H))
    f1 = bg * (1 - mask1) + person1 * mask1
    noise = lambda f: np.clip(f + rng.normal(0, 2, f.shape), 0, 255).astype(np.uint8)
    g0, g1 = noise(f0), noise(f1)
    flow = cv2.calcOpticalFlowFarneback(g0, g1, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    inner = cv2.erode(mask, np.ones((25, 25), np.uint8)) > 0              # avoid motion boundaries
    outer = cv2.dilate(mask1 + mask, np.ones((41, 41), np.uint8)) == 0
    med = np.median(flow[inner], axis=0); bgm = np.median(np.linalg.norm(flow[outer], axis=1))
    err = float(np.hypot(med[0] - a.dx, med[1] - a.dy))
    rep = dict(truth=[a.dx, a.dy], median_flow_patch=[round(float(med[0]), 3), round(float(med[1]), 3)],
               error_px=round(err, 3), background_median_mag=round(float(bgm), 4),
               mean_abs_flow=round(float(np.abs(flow).mean()), 4))      # 'motion amount' scalar for visuals
    print(json.dumps(rep))
    vis = np.hstack([cv2.cvtColor(g1, cv2.COLOR_GRAY2BGR), flow_hsv(flow), draw_arrows(g1, flow)])
    cv2.imwrite(os.path.join(a.out, "flow.png"), vis)
    sys.exit(0 if err < 0.25 and bgm < 0.1 else 1)


if __name__ == "__main__":
    main()
