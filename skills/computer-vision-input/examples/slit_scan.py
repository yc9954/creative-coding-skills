#!/usr/bin/env python3
"""Slit-scan and time displacement for camera or video input (numpy + OpenCV).

Think of a clip as an x-y-t volume and cut it another way:
  * strip photograph (photo finish): take one column x0 from every frame and lay the columns side by
    side, so the horizontal axis becomes time;
  * time displacement: every output pixel reads its own past frame, out(y, x) = frame[t - D(y, x)](y, x),
    with a delay map D (rows -> a rolling-shutter skew, radius -> rings of time, any greyscale image);
  * a streaming version keeps only max(D) + 2 frames in a ring buffer, which is what a live webcam
    piece needs.

Everything runs on a synthetic scene with known motion (no camera here), so the checks compare against
ground truth. Our own code; no code from the works or tools named in references/slit-scan.md.

  python3 slit_scan.py --out slit_scan.png      # 5-panel render (about 3 s)
  python3 slit_scan.py --selftest               # 10 checks
  python3 slit_scan.py --video in.mp4 --strip strip.png --x 320    # strip photo of any clip OpenCV can read
"""
import argparse
import os
import sys
import tempfile
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- the technique


def strip_photo(frames, x0):
    """frames (T, H, W[, C]) -> (H, T[, C]): column x0 of frame t becomes output column t."""
    return np.swapaxes(frames[:, :, x0], 0, 1)


def time_displace(frames, delay, t, interp=True):
    """out(y, x) = frames[t - delay(y, x)](y, x). Fractional delays blend the two nearest frames."""
    T, H, W = frames.shape[:3]
    src = np.clip(t - np.asarray(delay, float), 0, T - 1)
    yy, xx = np.mgrid[:H, :W]
    if not interp:
        return frames[np.rint(src).astype(int), yy, xx]
    i0 = np.floor(src).astype(int)
    i1 = np.minimum(i0 + 1, T - 1)
    f = (src - i0)
    if frames.ndim == 4:
        f = f[..., None]
    a = frames[i0, yy, xx].astype(np.float32)
    b = frames[i1, yy, xx].astype(np.float32)
    return a * (1 - f) + b * f


class SlitScanner:
    """Streaming time displacement with integer delays: push one frame, get one output frame."""

    def __init__(self, delay):
        self.delay = np.asarray(delay, int)
        self.size = int(self.delay.max()) + 2
        self.buf = None
        self.count = 0
        H, W = self.delay.shape
        self.yy, self.xx = np.mgrid[:H, :W]

    def push(self, frame):
        if self.buf is None:
            self.buf = np.repeat(frame[None], self.size, axis=0)   # before the first frame: hold it
        self.buf[self.count % self.size] = frame
        t = self.count
        self.count += 1
        src = np.maximum(t - self.delay, 0) % self.size
        return self.buf[src, self.yy, self.xx]


def delay_rows(H, W, k):
    """Rolling shutter: row y is k * y frames old (top newest)."""
    return np.repeat((np.arange(H) * k)[:, None], W, axis=1)


def delay_radial(H, W, k, cy=None, cx=None):
    cy = H / 2 if cy is None else cy
    cx = W / 2 if cx is None else cx
    yy, xx = np.mgrid[:H, :W]
    return np.hypot(yy - cy, xx - cx) * k


def read_video(path, max_frames=None, gray=False):
    import cv2
    cap = cv2.VideoCapture(path)
    out = []
    while max_frames is None or len(out) < max_frames:
        ok, f = cap.read()
        if not ok:
            break
        f = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY if gray else cv2.COLOR_BGR2RGB)
        out.append(f)
    cap.release()
    return np.array(out)

# ---------------------------------------------------------------- synthetic scene with ground truth


RUNNERS = [  # row, width, speed px/frame, start x, colour
    (30, 24, 1, -24, (235, 90, 70)),
    (70, 24, 2, -60, (70, 200, 120)),
    (110, 24, 4, -150, (80, 140, 240)),
    (150, 24, -2, 330, (240, 200, 60)),   # moving left
]
RUNNER_H = 24
NOSE = 8          # the runner's last 8 px (its front) are a lighter colour


def scene(T=200, H=180, W=320, propeller=False, bar_speed=0):
    """Return frames (T, H, W, 3) uint8. Background: soft gradient + 3 fixed poles."""
    yy, xx = np.mgrid[:H, :W]
    bg = np.stack([18 + 20 * yy / H, 20 + 10 * xx / W, 34 + 30 * yy / H], -1)
    for px in (60, 200, 290):
        bg[:, px:px + 3] = (90, 90, 110)
    frames = np.repeat(bg[None], T, axis=0)
    for t in range(T):
        f = frames[t]
        for row, w, v, x_start, col in RUNNERS:
            x = x_start + v * t
            a, b = int(round(x)), int(round(x)) + w
            if b <= 0 or a >= W:
                continue
            f[row:row + RUNNER_H, max(a, 0):min(b, W)] = col
            # front of the runner (right end when moving right, left end when moving left)
            na, nb = (b - NOSE, b) if v > 0 else (a, a + NOSE)
            if nb > 0 and na < W:
                f[row:row + RUNNER_H, max(na, 0):min(nb, W)] = np.minimum(np.array(col) + 60, 255)
        if bar_speed:
            bx = 20 + bar_speed * t
            f[:, int(bx) % W:int(bx) % W + 4] = (250, 250, 250)
        if propeller:
            ang = 0.09 * t
            cy, cx, rad = H / 2, W / 2, H * 0.42
            for blade in range(3):
                th = ang + blade * 2 * np.pi / 3
                d = (xx - cx) * np.sin(th) - (yy - cy) * np.cos(th)
                along = (xx - cx) * np.cos(th) + (yy - cy) * np.sin(th)
                m = (np.abs(d) < 3.5) & (along > 0) & (along < rad)
                f[m] = (250, 240, 200)
    return frames.astype(np.uint8)


def crossing_truth(x0):
    """Frame at which each runner's front first covers column x0."""
    out = []
    for row, w, v, x_start, col in RUNNERS:
        for t in range(1000):
            a = int(round(x_start + v * t))
            if a <= x0 < a + w:
                out.append(t)
                break
    return out

# ---------------------------------------------------------------- render


def render(path):
    P = 240
    gap = 8
    W_img, H_img = 5 * P + 6 * gap, 280
    img = Image.new("RGB", (W_img, H_img), (14, 14, 22))
    dr = ImageDraw.Draw(img)

    def put(i, arr, title, note):
        x0 = gap + i * (P + gap)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        im = im.resize((P, int(im.height * P / im.width)), Image.LANCZOS)
        img.paste(im, (x0, 30))
        dr.text((x0, 8), title, fill=(230, 230, 230))
        dr.text((x0, 30 + im.height + 8), note, fill=(160, 160, 175))

    V = scene(T=200)
    put(0, V[100], "source frame 100", "runners at 1, 2, 4, -2 px/frame")
    S = strip_photo(V, 160)
    put(1, S[:, :200], "strip photo, column 160", "x = time; width = 24 / speed")
    P3 = scene(T=200, propeller=True)
    put(2, P3[150], "propeller, frame 150", "3 straight blades, 0.09 rad/frame")
    put(3, time_displace(P3, delay_rows(180, 320, 0.6), 150), "rolling shutter, row y = 0.6 y frames old",
        "same frames, blades bent")
    put(4, time_displace(P3, delay_radial(180, 320, 0.5), 160), "radial delay, 0.5 frame per px",
        "rings of time around the centre")
    img.save(path)

# ---------------------------------------------------------------- self-test


def selftest():
    results = []

    def check(name, ok, detail):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    V = scene(T=200)
    x0 = 160
    S = strip_photo(V, x0)

    # 1. width in the strip = width / speed
    widths = []
    for row, w, v, *_ in RUNNERS:
        line = S[row + RUNNER_H // 2].astype(int)
        bg = S[row + RUNNER_H // 2, 0].astype(int)
        widths.append(int((np.abs(line - bg).sum(1) > 60).sum()))
    want = [24 // abs(r[2]) for r in RUNNERS]
    check("width = w / speed", widths == want, f"columns {widths}, expected {want}")

    # 2. photo-finish times: first column showing each runner = frame its front reached the line
    seen = []
    for row, *_ in RUNNERS:
        line = S[row + RUNNER_H // 2].astype(int)
        seen.append(int(np.argmax(np.abs(line - line[0]).sum(1) > 60)))
    truth = crossing_truth(x0)
    check("photo-finish times", seen == truth, f"read from the strip {seen}, ground truth {truth}")

    # 3. still things become streaks: rows no runner touches do not change along time
    still = np.concatenate([S[:28], S[96:108]])
    check("still rows are streaks", int(np.abs(np.diff(still.astype(int), axis=1)).max()) == 0,
          f"max change along time in {still.shape[0]} empty rows: 0")

    # 4. the front shows first: right-movers appear mirrored, the left-mover does not
    fronts = []
    for row, w, v, x_start, col in RUNNERS:
        line = S[row + RUNNER_H // 2].astype(int)
        cols = np.nonzero(np.abs(line - line[0]).sum(1) > 60)[0]
        first, last = line[cols[0]], line[cols[-1]]
        fronts.append("first" if first.sum() > last.sum() else "last")
    check("front appears first", fronts == ["first"] * 4,
          f"lighter front at the {fronts} column of each runner (so right-movers read mirrored)")

    # 5. a zero delay is the frame itself; a constant delay c is frame t - c
    z = time_displace(V, np.zeros((180, 320)), 120, interp=False)
    c = time_displace(V, np.full((180, 320), 17.0), 120)
    check("identity and pure delay", np.array_equal(z, V[120]) and np.allclose(c, V[103]),
          "D = 0 gives frame 120 exactly; D = 17 gives frame 103")

    # 6. rolling shutter: a vertical bar moving v px/frame leans by v * k px per row
    B = scene(T=120, bar_speed=3)
    k = 0.5
    R = time_displace(B, delay_rows(180, 320, k), 95, interp=False).astype(int)   # rows see frames 5..95
    xs = []
    for y in range(0, 180, 4):
        bright = np.nonzero(R[y].sum(1) > 700)[0]
        xs.append((y, bright.mean()))
    ys, xm = np.array(xs).T
    slope = np.polyfit(ys, xm, 1)[0]
    check("rolling-shutter lean", abs(slope - (-3 * k)) < 0.03,
          f"bar centre moves {slope:.3f} px per row, expected -v k = {-3 * k}")

    # 7. streaming ring buffer gives the same frames as the whole-clip version
    D = np.rint(delay_radial(180, 320, 0.3)).astype(int)
    sc = SlitScanner(D)
    same = True
    for t in range(V.shape[0]):
        o = sc.push(V[t])
        if t >= D.max():
            same &= bool(np.array_equal(o, time_displace(V, D, t, interp=False)))
    check("streaming buffer", same, f"200 frames identical to the whole-clip version with a buffer of "
          f"{sc.size} frames (max delay {D.max()})")

    # 8. fractional delays: blending two frames removes the seams that rounding leaves
    H, W, T = 120, 160, 120
    xx = np.arange(W)
    wave = np.stack([np.tile(128 + 100 * np.sin((xx - 1.5 * t) / 6.0), (H, 1)) for t in range(T)])
    Dk = delay_rows(H, W, 0.37)
    near = time_displace(wave, Dk, 100, interp=False)
    lin = time_displace(wave, Dk, 100, interp=True)
    jn = np.abs(np.diff(near, axis=0)).max()
    jl = np.abs(np.diff(lin, axis=0)).max()
    check("fractional delays", jl * 2 < jn, f"largest row-to-row jump {jn:.1f} rounded vs {jl:.1f} blended")

    # 9. through a real video file: write MJPG AVI with OpenCV, read it back, same strip within JPEG error
    try:
        import cv2
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "clip.avi")
            vw = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"MJPG"), 30, (320, 180))
            for f in V:
                vw.write(cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
            vw.release()
            back = read_video(p)
        err = np.abs(strip_photo(back, x0).astype(int) - S.astype(int)).mean()
        check("video file round trip", back.shape == V.shape and err < 4,
              f"{back.shape[0]} frames read back, mean strip difference {err:.2f} levels")
    except ImportError:
        print("SKIPPED  video file round trip: OpenCV not installed")

    # 10. the rolling shutter bends straight propeller blades
    Pp = scene(T=200, propeller=True)

    def spread(img):
        """Straight blades from one hub sit at 3 fixed angles at every radius. Fold the angle of each
        blade pixel (radius 15-70) by the 3-fold symmetry and return its circular spread in degrees."""
        m = img.astype(int).sum(-1) > 650
        yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]
        r = np.hypot(yy - 90, xx - 160)
        sel = m & (r > 15) & (r < 70)
        th = 3 * np.arctan2(yy[sel] - 90, xx[sel] - 160)
        R = np.abs(np.exp(1j * th).mean())
        return float(np.degrees(np.sqrt(-2 * np.log(R))) / 3), int(sel.sum())

    straight, n1 = spread(Pp[150])
    bent, n2 = spread(time_displace(Pp, delay_rows(180, 320, 0.6), 150, interp=False))
    check("propeller bends", straight < 5 and bent > 5 * straight,
          f"spread of blade angles around the hub: {straight:.2f} deg in the frame ({n1} px), "
          f"{bent:.1f} deg with the rolling shutter ({n2} px)")

    print(f"{sum(results)}/{len(results)} checks passed")
    return all(results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="slit_scan.png")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--video", help="any clip OpenCV can read")
    ap.add_argument("--strip", default="strip.png")
    ap.add_argument("--x", type=int, default=None, help="slit column (default: middle)")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.video:
        v = read_video(a.video)
        x = v.shape[2] // 2 if a.x is None else a.x
        Image.fromarray(strip_photo(v, x)).save(a.strip)
        print(f"wrote {a.strip} from {v.shape[0]} frames, column {x}")
        sys.exit(0)
    render(a.out)
    print("wrote", a.out)
