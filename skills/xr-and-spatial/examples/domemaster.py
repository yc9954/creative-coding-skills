"""Fisheye domemaster (angular / equidistant fisheye) rendering for planetarium & projection domes.
Renders the analytic scene directly AND by resampling an equirect frame (the usual production path:
render 360 equirect or cubemap, then convert), and checks the equidistant mapping numerically.
Usage: python3 domemaster.py <outdir> [--size 1024] [--fov 180] [--tilt 0]
  tilt: degrees the dome zenith is tilted toward the front (0 = flat planetarium, ~15-30 = tilted dome).
  Orientation used here: image top = toward the scene front (+z) - flip to match your theatre's convention.
Writes domemaster.png, domemaster_from_equirect.png, domemaster_report.json."""
import argparse, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spherical as sp


def basis(tilt_deg):
    """Camera looks at the zenith (+y) tipped by tilt toward the front; image up = toward the front."""
    t = np.radians(tilt_deg)
    fwd = np.array([0, np.cos(t), np.sin(t)])        # optical axis
    up = np.array([0, -np.sin(t), np.cos(t)])        # image 'up' direction in the world
    right = np.cross(up, fwd)                         # same handedness as the equirect (no mirroring)
    return fwd, right, up


def fisheye_dirs(size, fov_deg=180.0, tilt_deg=0.0, ss=1):
    """Per-pixel world directions for an equidistant fisheye: angle from axis = r * fov/2 (r in 0..1)."""
    n = size * ss
    x, y = np.meshgrid((np.arange(n) + 0.5) / n * 2 - 1, (np.arange(n) + 0.5) / n * 2 - 1)
    r, phi = np.hypot(x, y), np.arctan2(-y, x)        # -y: image rows go down, 'up' is +
    th = r * np.radians(fov_deg) / 2
    fwd, right, up = basis(tilt_deg)
    d = (np.cos(th)[..., None] * fwd + (np.sin(th) * np.cos(phi))[..., None] * right
         + (np.sin(th) * np.sin(phi))[..., None] * up)
    return d, r


def dir_to_fisheye(d, size, fov_deg=180.0, tilt_deg=0.0):
    """Inverse mapping: world direction -> fisheye pixel coords (x, y), for placing objects / testing."""
    fwd, right, up = basis(tilt_deg)
    th = np.arccos(np.clip(d @ fwd, -1, 1))
    phi = np.arctan2(d @ up, d @ right)
    r = th / (np.radians(fov_deg) / 2)
    return (r * np.cos(phi) + 1) / 2 * size, (1 - r * np.sin(phi)) / 2 * size


def render(fn, size, fov, tilt, ss=2):
    d, r = fisheye_dirs(size, fov, tilt, ss)
    img = fn(d) * (r <= 1)[..., None]                 # outside the circle: black
    return img.reshape(size, ss, size, ss, 3).mean(axis=(1, 3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--fov", type=float, default=180.0); ap.add_argument("--tilt", type=float, default=0.0)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = a.size
    direct = render(sp.scene, S, a.fov, a.tilt)
    eq = sp.scene(sp.equirect_dirs(4 * S, 2 * S))     # equirect source (as a renderer would output)
    via_eq = render(lambda d: sp.sample_equirect(eq, d), S, a.fov, a.tilt)
    err = np.abs(direct - via_eq) * 255
    # equidistant check: elevation e above the horizon must sit at radius (90 - e) / (fov/2) for tilt 0
    d0, r0 = fisheye_dirs(256, a.fov, 0.0)          # forward map only (independent of the inverse)
    _, lat0 = sp.dir_to_lonlat(d0[r0 <= 1])
    r_exp = (90 - np.degrees(lat0)) / (a.fov / 2)     # elevation above horizon -> expected radius
    r_meas = r0[r0 <= 1]
    # round trip pixel -> direction -> pixel at the current tilt
    d, rr = fisheye_dirs(64, a.fov, a.tilt)
    bx, by = dir_to_fisheye(d[rr < 0.98], 64, a.fov, a.tilt)
    gx, gy = np.meshgrid(np.arange(64) + 0.5, np.arange(64) + 0.5)
    rt = np.hypot(bx - gx[rr < 0.98], by - gy[rr < 0.98])
    # front marker (red, +z) must be at the top edge for tilt 0 (image up = front)
    fx, fy = dir_to_fisheye(np.array([0.0, 0.0, 1.0]), S, a.fov, 0.0)
    rep = {"size": S, "fov": a.fov, "tilt": a.tilt,
           "equidistant_radius_max_err": float(np.abs(r_meas - r_exp).max()),
           "pixel_roundtrip_max_err_px": float(rt.max()),
           "front_marker_px_tilt0": [round(float(fx), 2), round(float(fy), 2)],
           "direct_vs_from_equirect_mean_abs_0_255": float(err[direct.sum(-1) > 0].mean()),
           "direct_vs_from_equirect_p99": float(np.percentile(err[direct.sum(-1) > 0], 99))}
    to8 = lambda im: Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8))
    to8(direct).save(os.path.join(a.out, "domemaster.png"))
    to8(via_eq).save(os.path.join(a.out, "domemaster_from_equirect.png"))
    json.dump(rep, open(os.path.join(a.out, "domemaster_report.json"), "w"), indent=1)
    print(json.dumps(rep))
