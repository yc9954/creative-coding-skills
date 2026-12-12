#!/usr/bin/env python3
"""Blob tracking for installations: MOG2 background subtraction -> mask cleanup -> largest blob centroid
-> One Euro smoothing, plus frame-difference motion energy. Scores against ground truth if given.

Usage: track_blobs.py video.avi out_dir [--truth truth.csv] [--camera 0]   (--camera: live webcam index)
Writes out_dir/track.csv (frame, found, x, y, xs, ys, area, motion) and out_dir/annotated.png;
prints a JSON report (with --truth: mean/max/p95 error raw and smoothed, detection rate).
"""
import argparse, csv, json, math, os
import cv2
import numpy as np


class OneEuro:
    """1-euro filter (Casiez et al., CHI 2012): adaptive low-pass, less lag when moving fast."""
    def __init__(self, freq, mincutoff=1.0, beta=0.01, dcutoff=1.0):
        self.f, self.mc, self.beta, self.dc = freq, mincutoff, beta, dcutoff
        self.x = self.dx = None

    def _a(self, cutoff):
        tau = 1.0 / (2 * math.pi * cutoff); te = 1.0 / self.f
        return 1.0 / (1.0 + tau / te)

    def __call__(self, x):
        if self.x is None:
            self.x, self.dx = x, 0.0; return x
        dx = (x - self.x) * self.f
        self.dx += self._a(self.dc) * (dx - self.dx)
        self.x += self._a(self.mc + self.beta * abs(self.dx)) * (x - self.x)
        return self.x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?"); ap.add_argument("out")
    ap.add_argument("--truth"); ap.add_argument("--camera", type=int)
    ap.add_argument("--min-area", type=int, default=400); ap.add_argument("--warmup", type=int, default=30)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    cap = cv2.VideoCapture(a.camera if a.camera is not None else a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    bgs = cv2.createBackgroundSubtractorMOG2(history=300, varThreshold=32, detectShadows=True)
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fx, fy = OneEuro(fps, 1.0, 0.05), OneEuro(fps, 1.0, 0.05)   # tune: smoothing_test.py
    rows, prev_gray, snap, i = [], None, None, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.GaussianBlur(frame, (5, 5), 0)
        mask = bgs.apply(small, learningRate=-1 if i >= a.warmup else 0.1)   # learn fast while empty
        mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)[1]          # drop shadows (127)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k3, iterations=2)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        motion = 0.0                                                        # frame differencing
        if prev_gray is not None:
            diff = cv2.absdiff(gray, prev_gray)
            motion = float((diff > 25).mean())                              # fraction of changed pixels
        prev_gray = gray
        n, lab, stats, cents = cv2.connectedComponentsWithStats(mask, 8)
        found, x, y, area, xs, ys = 0, math.nan, math.nan, 0, math.nan, math.nan
        if i >= a.warmup and n > 1:
            j = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            if stats[j, cv2.CC_STAT_AREA] >= a.min_area:
                m = cv2.moments((lab == j).astype(np.uint8), binaryImage=True)
                x, y, area, found = m["m10"] / m["m00"], m["m01"] / m["m00"], int(stats[j, cv2.CC_STAT_AREA]), 1
                xs, ys = fx(x), fy(y)
        rows.append((i, found, x, y, xs, ys, area, motion))
        if i == 120:
            snap = (frame.copy(), mask.copy())
        i += 1
    cap.release()
    with open(os.path.join(a.out, "track.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["frame", "found", "x", "y", "xs", "ys", "area", "motion"])
        w.writerows([[r[0], r[1]] + [f"{v:.3f}" if isinstance(v, float) else v for v in r[2:]] for r in rows])
    rep = {"frames": len(rows), "fps": fps}
    truth = None
    if a.truth:
        truth = {int(r["frame"]): (float(r["x"]), float(r["y"])) for r in csv.DictReader(open(a.truth)) if r["present"] == "1"}
        ev = [(truth[r[0]], r) for r in rows if r[0] in truth]
        found = [(t, r) for t, r in ev if r[1]]
        e_raw = np.array([math.hypot(r[2] - t[0], r[3] - t[1]) for t, r in found])
        e_s = np.array([math.hypot(r[4] - t[0], r[5] - t[1]) for t, r in found])
        fp = sum(1 for r in rows if r[1] and r[0] not in truth)
        rep.update(detection_rate=len(found) / len(ev), false_positive_frames=fp,
                   err_raw_mean=float(e_raw.mean()), err_raw_p95=float(np.percentile(e_raw, 95)), err_raw_max=float(e_raw.max()),
                   err_smooth_mean=float(e_s.mean()), err_smooth_p95=float(np.percentile(e_s, 95)),
                   accel_rms_raw=float(np.sqrt(np.mean(np.diff([r[2] for _, r in found], 2) ** 2))),
                   accel_rms_smooth=float(np.sqrt(np.mean(np.diff([r[4] for _, r in found], 2) ** 2))))
        quiet = [r[7] for r in rows[1:a.warmup]]; busy = [r[7] for r in rows[a.warmup + 1:]]
        rep.update(motion_empty_mean=float(np.mean(quiet)), motion_visitor_mean=float(np.mean(busy)))
    if snap is not None:                                                    # annotated still
        img, mask = snap
        over = img.copy()
        cnts = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        cv2.drawContours(over, cnts, -1, (0, 255, 255), 1)                     # foreground mask outline
        pts = [(r[2], r[3]) for r in rows if r[1]]; spts = [(r[4], r[5]) for r in rows if r[1]]
        cv2.polylines(over, [np.int32(np.round(spts))], False, (255, 255, 0), 3, cv2.LINE_AA)
        cv2.polylines(over, [np.int32(np.round(pts))], False, (0, 0, 255), 2, cv2.LINE_AA)
        if truth:
            tp = [truth[k] for k in sorted(truth)]
            cv2.polylines(over, [np.int32(np.round(tp))], False, (0, 255, 0), 1, cv2.LINE_AA)
        r = rows[120]
        if r[1]:
            cv2.drawMarker(over, (int(r[2]), int(r[3])), (255, 255, 255), cv2.MARKER_CROSS, 18, 2)
        cv2.putText(over, "green=truth red=raw cyan=1euro (lags)", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        bar = np.zeros((60, img.shape[1], 3), np.uint8)                     # motion energy strip
        mv = np.array([r[7] for r in rows]); mv = np.clip(mv / max(1e-6, np.percentile(mv, 98)), 0, 1)
        for k in range(1, len(rows)):
            x0, x1 = int((k - 1) * img.shape[1] / len(rows)), int(k * img.shape[1] / len(rows))
            cv2.line(bar, (x0, 58 - int(55 * mv[k - 1])), (x1, 58 - int(55 * mv[k])), (0, 200, 255), 1)
        cv2.putText(bar, "motion energy", (5, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        cv2.imwrite(os.path.join(a.out, "annotated.png"), np.vstack([over, bar]))
    print(json.dumps(rep))
    json.dump(rep, open(os.path.join(a.out, "track_report.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
