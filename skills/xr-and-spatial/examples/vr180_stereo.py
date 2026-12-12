"""VR180 stereo frame: ray-trace a few spheres from two eye positions into 180-degree equirect halves and
pack them side by side (left eye | right eye), the layout VR180 players expect (plus metadata, see refs).
Checks that each sphere's measured angular position per eye matches the eye geometry.
Usage: python3 vr180_stereo.py <outdir> [--size 1024] [--ipd 0.064]  -> vr180_sbs.png, vr180_report.json
Note: two fixed eye positions are correct for looking forward; for full 360 stereo use omni-directional
stereo (ODS: per-column eye offset) - see references/stereo-360-dome.md."""
import argparse, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spherical as sp

SPHERES = [  # centre (x, y, z) in metres (+z forward, +y up), radius, colour
    ((0.0, 0.0, 2.0), 0.35, (0.95, 0.3, 0.2)), ((-1.2, 0.3, 3.5), 0.5, (0.2, 0.8, 0.35)),
    ((0.9, -0.4, 1.2), 0.18, (0.95, 0.85, 0.2)), ((2.2, 1.2, 6.0), 0.9, (0.3, 0.5, 1.0))]


def eye_dirs(n):
    """180x180 deg equirect half: lon, lat in [-90, 90] deg, n x n pixels."""
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    return sp.lonlat_to_dir(np.pi * u - np.pi / 2, np.pi / 2 - np.pi * v)


def trace(origin, d):
    col = sp.scene(d)                                 # environment (sky / ground) at infinity
    tbest = np.full(d.shape[:-1], np.inf); ids = np.full(d.shape[:-1], -1)
    for i, (c, r, rgb) in enumerate(SPHERES):
        oc = origin - np.array(c)
        b = d @ oc; disc = b * b - (oc @ oc - r * r)
        t = -b - np.sqrt(np.maximum(disc, 0))
        hit = (disc > 0) & (t > 0) & (t < tbest)
        tbest[hit] = t[hit]; ids[hit] = i
    for i, (c, r, rgb) in enumerate(SPHERES):
        m = ids == i
        p = origin + d[m] * tbest[m][:, None]
        nrm = (p - np.array(c)) / r
        lam = np.clip(nrm @ np.array([0.4, 0.8, -0.45]), 0, 1)[:, None]
        col[m] = np.array(rgb) * (0.25 + 0.75 * lam)
    return col, ids


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--ipd", type=float, default=0.064)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    n, ss = a.size, 2
    d = eye_dirs(n * ss)
    eyes = {"L": np.array([-a.ipd / 2, 0, 0]), "R": np.array([a.ipd / 2, 0, 0])}
    imgs, rep = {}, {"ipd_m": a.ipd, "per_eye_px": n, "spheres": []}
    meas = {}
    for k, o in eyes.items():
        col, ids = trace(o, d)
        imgs[k] = col.reshape(n, ss, n, ss, 3).mean(axis=(1, 3))
        lon, lat = sp.dir_to_lonlat(d)
        meas[k] = [(np.degrees(lon[ids == i]).mean(), np.degrees(lat[ids == i]).mean()) for i in range(len(SPHERES))]
    worst = 0.0
    for i, (c, r, _) in enumerate(SPHERES):
        exp = {k: np.degrees(sp.dir_to_lonlat(np.array(c) - o)[0]) for k, o in eyes.items()}
        disp_exp, disp_meas = exp["L"] - exp["R"], meas["L"][i][0] - meas["R"][i][0]
        worst = max(worst, abs(disp_exp - disp_meas))
        rep["spheres"].append({"dist_m": round(float(np.linalg.norm(c)), 3), "disparity_deg_expected": round(float(disp_exp), 4),
                               "disparity_deg_measured": round(float(disp_meas), 4)})
    rep["max_disparity_err_deg"] = float(worst)
    rep["deg_per_px"] = 180.0 / n
    sbs = np.concatenate([imgs["L"], imgs["R"]], 1)
    Image.fromarray((np.clip(sbs, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)).save(os.path.join(a.out, "vr180_sbs.png"))
    json.dump(rep, open(os.path.join(a.out, "vr180_report.json"), "w"), indent=1)
    print(json.dumps(rep))
