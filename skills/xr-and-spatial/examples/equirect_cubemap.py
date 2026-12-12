"""Equirectangular <-> cubemap conversion in numpy, with round-trip error against an analytic scene.
Usage: python3 equirect_cubemap.py <outdir> [--width 2048]
Writes equirect.png (2:1), cubemap_cross.png (4x3 cross: U above F; L F R B row; D below F),
cubemap_faces/{F,R,B,L,U,D}.png and cubemap_report.json."""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spherical as sp


def srgb8(x):
    return (np.clip(x, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)


def equirect_to_cube(eq, N):
    return {f: sp.sample_equirect(eq, sp.face_dirs(f, N)) for f in sp.FACES}


def cube_to_equirect(faces, W):
    return sp.sample_cubemap(faces, sp.equirect_dirs(W, W // 2))


def supersample(fn, dirs_fn, n, ss=2):
    """Render an analytic function with ss x ss supersampling (box filter) -> anti-aliased reference."""
    big = fn(dirs_fn(n * ss))
    h, w = big.shape[:2]
    return big.reshape(h // ss, ss, w // ss, ss, -1).mean(axis=(1, 3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--width", type=int, default=2048)
    a = ap.parse_args(); os.makedirs(os.path.join(a.out, "cubemap_faces"), exist_ok=True)
    W, N = a.width, a.width // 4                      # Bourke's default: face size = equirect width / 4
    eq = supersample(sp.scene, lambda n: sp.equirect_dirs(n, n // 2), W)
    faces = equirect_to_cube(eq, N)
    ref_faces = {f: supersample(sp.scene, lambda n, f=f: sp.face_dirs(f, n), N) for f in sp.FACES}
    face_err = np.concatenate([np.abs(faces[f] - ref_faces[f]).ravel() for f in sp.FACES]) * 255
    back = cube_to_equirect(faces, W)
    rt = np.abs(back - eq) * 255
    band = rt[W // 2 // 6: W // 2 * 5 // 6]           # |lat| < 60 deg, away from pole squeeze
    # orientation sanity: the red marker (front, +z) must land in the middle of the F face and the
    # centre column of the equirect; green (+x, right) at lon = +90 deg (3/4 of the width).
    red_f = np.unravel_index(np.argmax(faces["F"][..., 0] - faces["F"][..., 1]), (N, N))
    row = eq[W // 4]                                  # equator row
    green_u = int(np.argmax(row[:, 1] - row[:, 0] - row[:, 2]))
    rep = {"equirect": [W, W // 2], "face": N,
           "eq_to_cube_vs_analytic_mean_abs_0_255": float(face_err.mean()), "p99": float(np.percentile(face_err, 99)),
           "roundtrip_mean_abs_0_255": float(rt.mean()), "roundtrip_p99": float(np.percentile(rt, 99)),
           "roundtrip_mean_abs_lat60": float(band.mean()),
           "red_marker_on_F_px": [int(red_f[1]), int(red_f[0])], "green_marker_equirect_u": green_u}
    Image.fromarray(srgb8(eq)).save(os.path.join(a.out, "equirect.png"))
    for f in sp.FACES:
        Image.fromarray(srgb8(faces[f])).save(os.path.join(a.out, "cubemap_faces", f + ".png"))
    cross = Image.new("RGB", (4 * N, 3 * N), (24, 24, 24)); dr = ImageDraw.Draw(cross)
    for f, (cx, cy) in {"U": (1, 0), "L": (0, 1), "F": (1, 1), "R": (2, 1), "B": (3, 1), "D": (1, 2)}.items():
        cross.paste(Image.fromarray(srgb8(faces[f])), (cx * N, cy * N))
        dr.rectangle([cx * N, cy * N, cx * N + N - 1, cy * N + N - 1], outline=(255, 255, 255))
        dr.text((cx * N + 8, cy * N + 6), f, fill=(255, 255, 255))
    cross.save(os.path.join(a.out, "cubemap_cross.png"))
    json.dump(rep, open(os.path.join(a.out, "cubemap_report.json"), "w"), indent=1)
    print(json.dumps(rep))
