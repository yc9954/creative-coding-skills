#!/usr/bin/env python3
"""Camera -> projector coordinate mapping with a homography (for floor/wall-projection interaction).

Usage: homography.py out_dir [--noise 0.7]
Simulates calibration: the projector shows a 4x4 grid of dots at KNOWN projector pixels; the camera
'sees' them through an unknown perspective (H_true) plus detection noise. cv2.findHomography fits
camera->projector; we report the mapping error on 200 held-out points (projector px) - once for exact
camera positions (calibration quality) and once with camera noise (what a tracked blob sees) - and
save out_dir/homography.png (camera view with detected dots | the camera image warped into projector space).
Exit 1 if the calibration (noise-free) mean error > 2 projector px.  Valid only for a PLANAR surface (floor/wall); see SKILL.md.
"""
import argparse, json, os, sys
import cv2
import numpy as np

PW, PH = 1920, 1080          # projector resolution
CW, CH = 640, 480            # camera resolution


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--noise", type=float, default=0.7)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(11)
    # unknown ground truth: where the projector's corners land in the camera image (keystoned)
    proj_corners = np.float32([[0, 0], [PW, 0], [PW, PH], [0, PH]])
    cam_corners = np.float32([[112, 88], [541, 61], [600, 420], [58, 395]])
    H_p2c = cv2.getPerspectiveTransform(proj_corners, cam_corners)
    # calibration: 3x3 dot grid in projector space -> observed in camera (+ detection noise)
    gx, gy = np.meshgrid(np.linspace(0.05, 0.95, 4) * PW, np.linspace(0.05, 0.95, 4) * PH)
    proj_pts = np.float32(np.stack([gx.ravel(), gy.ravel()], 1))
    cam_pts = cv2.perspectiveTransform(proj_pts[None], H_p2c)[0] + rng.normal(0, a.noise, proj_pts.shape)
    # method 0 = least squares on all points; use cv2.RANSAC (threshold in PROJECTOR px) if detections can be wrong
    H_c2p, inliers = cv2.findHomography(np.float32(cam_pts), proj_pts, 0)
    # held-out test: random projector points, seen by the camera (noisy), mapped back
    test_p = np.float32(rng.uniform([0, 0], [PW, PH], (200, 2)))
    test_c = cv2.perspectiveTransform(test_p[None], H_p2c)[0]
    err = np.linalg.norm(cv2.perspectiveTransform(test_c[None], H_c2p)[0] - test_p, axis=1)
    test_n = np.float32(test_c + rng.normal(0, a.noise, test_c.shape))
    err_n = np.linalg.norm(cv2.perspectiveTransform(test_n[None], H_c2p)[0] - test_p, axis=1)
    rep = dict(points=len(proj_pts), noise_cam_px=a.noise,
               calib_err_mean_proj_px=round(float(err.mean()), 3), calib_err_max_proj_px=round(float(err.max()), 3),
               noisy_err_mean_proj_px=round(float(err_n.mean()), 3),
               proj_px_per_cam_px=round(float(PW / (cam_corners[1, 0] - cam_corners[0, 0])), 2),
               H_cam_to_proj=np.round(H_c2p, 6).tolist())
    print(json.dumps(rep))
    # visual: synthetic camera frame of the projected checkerboard + dots
    board = np.uint8(((np.indices((PH, PW)) // 120).sum(0) % 2) * 160 + 40)
    board = cv2.cvtColor(board, cv2.COLOR_GRAY2BGR)
    for p in proj_pts:
        cv2.circle(board, (int(p[0]), int(p[1])), 28, (0, 255, 255), -1)
    cam = cv2.warpPerspective(board, H_p2c, (CW, CH), borderValue=(25, 25, 25))
    cam = np.clip(cam + rng.normal(0, 4, cam.shape), 0, 255).astype(np.uint8)
    for c in cam_pts:
        cv2.drawMarker(cam, (int(c[0]), int(c[1])), (0, 0, 255), cv2.MARKER_CROSS, 16, 2)
    rect = cv2.warpPerspective(cam, H_c2p, (PW, PH))                       # camera image in projector space
    rect = cv2.resize(rect, (int(PW * CH / PH), CH))
    cv2.putText(cam, "camera view (red = detected dots)", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(rect, "warped to projector space", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.imwrite(os.path.join(a.out, "homography.png"), np.hstack([cam, rect]))
    sys.exit(0 if err.mean() < 2.0 else 1)


if __name__ == "__main__":
    main()
