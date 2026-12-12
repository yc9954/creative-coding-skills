#!/usr/bin/env python3
"""Render a PNG frame sequence driven by the per-frame feature CSV from features.py.

Usage: render_from_features.py features.csv frames_dir/ [--size 640x360] [--montage m.png]
                               [--timeline t.png --truth truth.json]
Then mux:  ffmpeg -y -framerate 30 -i frames_dir/f_%05d.png -i in.wav \
             -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest out.mp4
Frame N <-> features row N: rendering is fully determined by the CSV (no wall clock).
"""
import argparse, colorsys, csv, json, math, os
from PIL import Image, ImageDraw


def load(path):
    rows = list(csv.DictReader(open(path)))
    return [{k: float(v) for k, v in r.items()} for r in rows]


def draw_frame(r, W, H):
    hue = (0.62 + 0.08 * math.sin(2 * math.pi * r["beat_phase"])) % 1.0
    bg = tuple(int(255 * c) for c in colorsys.hsv_to_rgb(hue, 0.7, 0.08 + 0.17 * r["bass_n"]))
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    cx, cy = W / 2, H * 0.45
    R = H * (0.12 + 0.16 * r["env"])                       # kick envelope -> size (punchy)
    # treble -> spoke length, mid -> spoke width
    n = 48
    for i in range(n):
        a = 2 * math.pi * i / n + 0.3 * r["beat_phase"]
        L = R + H * 0.05 + H * 0.22 * r["treble_n"] * (0.6 + 0.4 * math.sin(7 * a))
        d.line([(cx + R * math.cos(a), cy + R * math.sin(a)), (cx + L * math.cos(a), cy + L * math.sin(a))],
               fill=(120, 220, 255), width=max(1, int(1 + 5 * r["mid_n"])))
    c = tuple(int(255 * v) for v in colorsys.hsv_to_rgb(0.95 - 0.1 * r["env"], 0.8, 0.6 + 0.4 * r["env"]))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=c)
    if r["onset"] > 0:                                     # flash ring on the detected onset frame
        d.ellipse([cx - R * 1.5, cy - R * 1.5, cx + R * 1.5, cy + R * 1.5], outline=(255, 255, 255), width=4)
    # three band meters
    for j, (k, col) in enumerate([("bass_n", (255, 90, 90)), ("mid_n", (255, 210, 80)), ("treble_n", (90, 200, 255))]):
        x0 = 20 + j * 34; h = (H * 0.25) * min(1.0, r[k])
        d.rectangle([x0, H - 15 - h, x0 + 24, H - 15], fill=col)
    d.text((W - 150, H - 22), f"t={r['time']:.2f}s", fill=(230, 230, 230))
    return im


def timeline(rows, truth, W=1200, H=420):
    im = Image.new("RGB", (W, H), (16, 16, 22)); d = ImageDraw.Draw(im)
    T = rows[-1]["time"] or 1
    X = lambda t: 40 + (W - 60) * t / T
    lanes = [("bass_n", (255, 90, 90)), ("mid_n", (255, 210, 80)), ("treble_n", (90, 200, 255)),
             ("flux", (200, 200, 200)), ("env", (255, 120, 220))]
    lh = (H - 80) / len(lanes)
    for i, (k, col) in enumerate(lanes):
        y0 = 20 + i * lh; d.text((4, y0), k[:6], fill=col)
        pts = [(X(r["time"]), y0 + lh - 4 - (lh - 8) * min(1.0, r[k])) for r in rows]
        d.line(pts, fill=col, width=1)
    yb = H - 55
    d.text((4, yb - 2), "truth", fill=(120, 255, 120)); d.text((4, yb + 18), "onset", fill=(255, 255, 255))
    for t in truth:
        d.line([(X(t), yb), (X(t), yb + 14)], fill=(120, 255, 120), width=2)
    for r in rows:
        if r["onset"] > 0:
            d.line([(X(r["time"]), yb + 18), (X(r["time"]), yb + 32)], fill=(255, 255, 255), width=2)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("frames")
    ap.add_argument("--size", default="640x360"); ap.add_argument("--montage")
    ap.add_argument("--timeline"); ap.add_argument("--truth")
    a = ap.parse_args()
    W, H = map(int, a.size.split("x")); rows = load(a.csv); os.makedirs(a.frames, exist_ok=True)
    for r in rows:
        draw_frame(r, W, H).save(os.path.join(a.frames, f"f_{int(r['frame']):05d}.png"))
    if a.montage:                                          # 12 consecutive frames around the 5th onset
        on = [int(r["frame"]) for r in rows if r["onset"] > 0]
        s = max(0, (on[4] if len(on) > 4 else 0) - 3)
        tiles = [Image.open(os.path.join(a.frames, f"f_{i:05d}.png")) for i in range(s, min(s + 12, len(rows)))]
        tw, th = W // 2, H // 2; m = Image.new("RGB", (tw * 4, th * 3))
        for i, t in enumerate(tiles):
            m.paste(t.resize((tw, th)), ((i % 4) * tw, (i // 4) * th))
        m.save(a.montage)
    if a.timeline:
        truth = json.load(open(a.truth))["kicks"] if a.truth else []
        timeline(rows, truth).save(a.timeline)
    print(f"rendered {len(rows)} frames to {a.frames}")


if __name__ == "__main__":
    main()
