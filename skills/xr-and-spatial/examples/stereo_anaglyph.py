"""Stereo pair from an image + depth map (depth-image-based rendering), then anaglyph and side-by-side.
Checks the disparity actually present in the pair with OpenCV block matching against the depth-derived truth.
Usage: python3 stereo_anaglyph.py <outdir> [--baseline-px 24]
Writes stereo_sbs.png (L|R), anaglyph_dubois.png, anaglyph_color.png, depth.png, stereo_report.json."""
import argparse, json, os
import numpy as np
import cv2
from PIL import Image

W, H = 960, 540


def make_scene(rng):
    """Procedural image + metric depth (m): textured wall at 6 m, three discs at 1.5-3 m."""
    y, x = np.mgrid[0:H, 0:W].astype(float)
    tex = 0.5 + 0.25 * np.sin(x / 7.0 + np.sin(y / 23.0) * 3) * np.cos(y / 9.0) + 0.1 * rng.random((H, W))
    img = np.stack([tex * 0.6, tex * 0.7, tex * 0.9], -1)
    depth = np.full((H, W), 6.0)
    for (cx, cy, rad, z, col) in [(300, 280, 110, 3.0, (0.9, 0.3, 0.2)), (560, 220, 80, 2.0, (0.2, 0.8, 0.3)),
                                  (720, 360, 60, 1.5, (0.95, 0.85, 0.2))]:
        m = (x - cx) ** 2 + (y - cy) ** 2 < rad ** 2
        shade = (0.6 + 0.4 * np.cos((x - cx) / rad * 1.4) * np.cos((y - cy) / rad * 1.4))[..., None]
        spots = 0.85 + 0.15 * np.sign(np.sin(x / 5) * np.sin(y / 5))[..., None]   # texture for matching
        img[m] = (np.array(col) * shade * spots)[m]
        depth[m] = z
    return np.clip(img, 0, 1), depth


def render_eye(img, disp, sign):
    """Forward-warp each pixel by sign*disp/2, far-to-near so near wins; fill holes from the far side."""
    out = np.zeros_like(img); written = np.zeros((H, W), bool)
    ys, xs = np.mgrid[0:H, 0:W]
    xt = np.round(xs + sign * disp / 2).astype(int)
    ok = (xt >= 0) & (xt < W)
    order = np.argsort(disp[ok])                      # far first, near last -> near overwrites
    yy, xx, xd = ys[ok][order], xt[ok][order], xs[ok][order]
    out[yy, xx] = img[yy, xd]; written[yy, xx] = True
    hole = ~written
    for _ in range(int(np.abs(disp).max()) + 2):      # disocclusions: copy background from the outer side
        if not hole.any(): break
        src = np.roll(out, sign, axis=1); srch = np.roll(hole, sign, axis=1)
        fill = hole & ~srch
        out[fill] = src[fill]; hole &= ~fill
    return out


def srgb_to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin_to_srgb(c): return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)


# Dubois least-squares red-cyan matrices (linear RGB), from his Photoshop how-to PDF.
DL = np.array([[0.437, 0.449, 0.164], [-0.062, -0.062, -0.024], [-0.048, -0.050, -0.017]])
DR = np.array([[-0.011, -0.032, -0.007], [0.377, 0.761, 0.009], [-0.026, -0.093, 1.234]])


def anaglyph_dubois(L, R):
    l, r = srgb_to_lin(L), srgb_to_lin(R)
    return lin_to_srgb(np.clip(l @ DL.T, 0, 1) + np.clip(r @ DR.T, 0, 1))


def anaglyph_color(L, R):
    return np.concatenate([L[..., :1], R[..., 1:]], -1)   # red from left, green+blue from right


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--baseline-px", type=float, default=24.0)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    img, depth = make_scene(np.random.default_rng(2))
    zero_plane = 3.0                                  # objects at 3 m sit on the screen plane
    disp = a.baseline_px * (zero_plane / depth)       # px, positive = nearer; uncrossed for the wall
    disp_rel = disp - a.baseline_px                   # screen-relative: <0 behind screen, >0 in front
    L, R = render_eye(img, disp_rel, +1), render_eye(img, disp_rel, -1)
    gl, gr = [(cv2.cvtColor((v * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)) for v in (L, R)]
    sgbm = cv2.StereoSGBM_create(minDisparity=-48, numDisparities=96, blockSize=7, P1=8 * 49, P2=32 * 49,
                                 uniquenessRatio=5, speckleWindowSize=50, speckleRange=2)
    est = sgbm.compute(gl, gr).astype(float) / 16.0   # L->R disparity (x_L - x_R)
    truth = {"wall_6m": disp_rel[10, 10], "red_3m": disp_rel[280, 300], "green_2m": disp_rel[220, 560],
             "yellow_1.5m": disp_rel[360, 720]}
    probes = {"wall_6m": (slice(60, 120), slice(80, 160)), "red_3m": (slice(250, 310), slice(270, 330)),
              "green_2m": (slice(200, 240), slice(540, 580)), "yellow_1.5m": (slice(345, 375), slice(705, 735))}
    meas = {k: float(np.median(est[p][est[p] > -48])) for k, p in probes.items()}
    rep = {"baseline_px": a.baseline_px, "zero_parallax_m": zero_plane,
           "expected_disparity_px": {k: round(float(v), 3) for k, v in truth.items()},
           "measured_disparity_px": meas,
           "max_abs_err_px": float(max(abs(meas[k] - truth[k]) for k in truth))}
    to8 = lambda v: Image.fromarray((np.clip(v, 0, 1) * 255).round().astype(np.uint8))
    to8(np.concatenate([L, R], 1)).save(os.path.join(a.out, "stereo_sbs.png"))
    to8(anaglyph_dubois(L, R)).save(os.path.join(a.out, "anaglyph_dubois.png"))
    to8(anaglyph_color(L, R)).save(os.path.join(a.out, "anaglyph_color.png"))
    to8(np.repeat((1 / depth / (1 / 1.5))[..., None], 3, -1)).save(os.path.join(a.out, "depth.png"))
    json.dump(rep, open(os.path.join(a.out, "stereo_report.json"), "w"), indent=1)
    print(json.dumps(rep))
