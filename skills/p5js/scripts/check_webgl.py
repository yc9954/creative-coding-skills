#!/usr/bin/env python3
"""Pixel checks for p5.js 2.x WEBGL mode rendered headless with render-webgl.mjs (headless-gl, WebGL 1).

Each check writes a tiny sketch, renders it and measures the PNG:
  python3 check_webgl.py [--keep DIR]
Facts checked against p5 2.4's own source: WebGL 2 is tried first and WebGL 1 is the fallback; the default
camera sits at eyeZ = 800 with fov = 2 atan(height / 2 / 800), so the z = 0 plane maps 1:1 to pixels; the
WEBGL origin is the canvas centre; baseMaterialShader().modify({'Vertex getWorldInputs': ...}) edits vertices.
"""
import argparse
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def render(src, d, name, extra=()):
    js = os.path.join(d, name + ".js")
    png = os.path.join(d, name + ".png")
    with open(js, "w") as fh:
        fh.write(src)
    r = subprocess.run(["node", os.path.join(HERE, "render-webgl.mjs"), js, "--out", png, *extra],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError(f"{name}: render failed\n{r.stdout}\n{r.stderr}")
    return np.asarray(Image.open(png).convert("RGB")).astype(int), r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep")
    a = ap.parse_args()
    d = a.keep or tempfile.mkdtemp()
    os.makedirs(d, exist_ok=True)
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    rect = """function setup(){ createCanvas(200, 150, WEBGL); noLoop(); }
function draw(){ background(20); noStroke(); fill(255, 0, 0); %s rect(-50, -25, 100, 50);
  loadPixels(); const c = get(100, 75); console.log('GET', c.join(',')); }"""
    img, out = render(rect % "ortho();", d, "ortho_rect")
    m = (img[..., 0] == 255) & (img[..., 1] == 0) & (img[..., 2] == 0)
    ys, xs = np.nonzero(m)
    got = re.search(r"GET (\S+)", out)
    check("webglVersion=webgl" in out and (xs.min(), xs.max(), ys.min(), ys.max(), int(m.sum())) == (50, 149, 50, 99, 5000)
          and got and got.group(1) == "255,0,0,255",
          f"WebGL 2 is refused here and p5 falls back to WebGL 1 by itself; with ortho() rect(-50, -25, 100, 50) fills exactly "
          f"x 50..149, y 50..99 ({int(m.sum())} pixels of pure red) on a 200 x 150 canvas, so the origin is the centre; "
          f"get(100, 75) inside the sketch reads {got.group(1) if got else None}")

    img2, _ = render(rect % "", d, "persp_rect")
    m2 = (img2[..., 0] > 128) & (img2[..., 1] < 128)
    same = int((m2 != m).sum())
    check(same == 0, f"default perspective camera (eyeZ 800, fov 2 atan(75/800) = {math.degrees(2 * math.atan(75 / 800)):.2f} deg here): "
          f"the same rect at z = 0 covers the same pixels as with ortho() ({same} differ)")

    sph = """function setup(){ createCanvas(240, 240, WEBGL); noLoop(); }
function draw(){ background(0); noStroke(); ortho(); fill(255); directionalLight(255, 255, 255, 0, 0, -1);
  sphere(100, 96, 64); }"""
    img3, _ = render(sph, d, "lambert")
    yy, xx = np.mgrid[0:240, 0:240]
    r = np.hypot(xx + 0.5 - 120, yy + 0.5 - 120) / 100
    inside = r < 0.97
    nz = np.sqrt(np.clip(1 - r ** 2, 0, 1))
    err = np.abs(img3[..., 0] / 255 - 0.73 * nz)[inside]
    out_bg = int(img3[r > 1.03].max())
    check(err.mean() < 0.01 and np.percentile(err, 99) < 0.03 and out_bg == 0,
          f"Lambert shading: a white sphere under a white directional light from the viewer is 0.73 x 255 n_z bright "
          f"(centre {img3[120, 120, 0]}, not 255: p5's lighting shader multiplies diffuse by a constant diffuseFactor = 0.73), "
          f"mean error {255 * err.mean():.2f} / 255 levels, 99th percentile {255 * np.percentile(err, 99):.1f} over {int(inside.sum())} pixels "
          "(facets of the 96 x 64 mesh); outside it stays black")

    dep = """function setup(){ createCanvas(160, 120, WEBGL); noLoop(); }
function draw(){ background(0); noStroke(); ortho();
  push(); translate(0, 0, 50); fill(0, 255, 0); plane(60, 60); pop();
  push(); translate(20, 0, -50); fill(0, 0, 255); plane(60, 60); pop(); }"""
    img4, _ = render(dep, d, "depth")
    ov = img4[60, 85]
    far = img4[60, 120]
    check(tuple(int(v) for v in ov) == (0, 255, 0) and tuple(int(v) for v in far) == (0, 0, 255),
          f"depth test: a far plane drawn after a near one stays hidden where they overlap (overlap pixel {tuple(int(v) for v in ov)}, "
          f"far-only pixel {tuple(int(v) for v in far)})")

    hook = """let sh;
function setup(){ createCanvas(240, 160, WEBGL); noLoop();
  sh = baseMaterialShader().modify({ 'Vertex getWorldInputs': `(Vertex inputs) {
      inputs.position.x += 40.0; return inputs; }` }); }
function draw(){ background(0); noStroke(); ortho(); %s fill(255); lights(); sphere(40, 48, 32); }"""
    plain, _ = render(hook % "", d, "hook_plain")
    moved, _ = render(hook % "shader(sh);", d, "hook_moved")
    cx = lambda im: float(np.nonzero(im.max(-1) > 10)[1].mean())
    shift = cx(moved) - cx(plain)
    check(abs(shift - 40) < 0.5, f"p5.strands hook: baseMaterialShader().modify with 'Vertex getWorldInputs' adding 40 to x moves the lit "
          f"sphere's silhouette by {shift:.2f} px under ortho()")

    ex = os.path.join(HERE, "..", "examples", "webgl", "lit-forms.js")
    a1, _ = render(open(ex).read(), d, "det_a", ("--seed", "5"))
    a2, _ = render(open(ex).read(), d, "det_b", ("--seed", "5"))
    a3, _ = render(open(ex).read(), d, "det_c", ("--seed", "6"))
    check(np.array_equal(a1, a2) and not np.array_equal(a1, a3) and a1.mean(-1).std() > 10,
          f"examples/webgl/lit-forms.js: same seed gives identical pixels, another seed a different picture (stddev {a1.mean(-1).std():.1f})")
    print(f"{total - bad}/{total} checks passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
