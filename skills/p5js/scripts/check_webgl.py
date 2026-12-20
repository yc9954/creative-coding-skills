#!/usr/bin/env python3
"""Pixel checks for p5.js 2.x WEBGL mode rendered headless with render-webgl.mjs (headless-gl, WebGL 1).

Each check writes a tiny sketch, renders it and measures the PNG:
  python3 check_webgl.py [--keep DIR]
Facts checked against p5 2.4's own source: WebGL 2 is tried first and WebGL 1 is the fallback; the default
camera sits at eyeZ = 800 with fov = 2 atan(height / 2 / 800), so the z = 0 plane maps 1:1 to pixels; the
WEBGL origin is the canvas centre; baseMaterialShader().modify({'Vertex getWorldInputs': ...}) edits vertices.
"""
import argparse
import json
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

    fbt = """let fb, g;
function setup(){ createCanvas(200, 150, WEBGL); noLoop(); fb = createFramebuffer();
  g = createGraphics(64, 64); g.background(0, 0, 255); g.noStroke(); g.fill(255, 255, 0); g.rect(0, 0, 32, 64); }
function draw(){ fb.begin(); clear(); background(0); noStroke(); fill(0, 255, 0); ortho(); rect(-20, -20, 40, 40); fb.end();
  background(30); ortho(); noStroke(); image(fb, -100, -75, 100, 75); texture(g); plane(64, 64);
  loadPixels(); console.log('PX', [get(50, 37), get(84, 75), get(116, 75)].map(c => c.slice(0, 3).join(',')).join(';')); }"""
    _, out = render(fbt, d, "fb_texture")
    px = re.search(r"PX (\S+)", out)
    check(px and px.group(1) == "0,255,0;255,255,0;0,0,255" and "depth textures" in out,
          f"createFramebuffer() content drawn with image() and a createGraphics() layer used as texture() read back exactly "
          f"({px.group(1) if px else None}); headless-gl has no depth textures, so p5 warns and falls back to a framebuffer without depth")

    rd = """const N = 64; let A, B, sim, init;
const V = `precision highp float; attribute vec3 aPosition; attribute vec2 aTexCoord;
uniform mat4 uProjectionMatrix; uniform mat4 uModelViewMatrix; varying vec2 vUv;
void main(){ vUv = aTexCoord; gl_Position = uProjectionMatrix * uModelViewMatrix * vec4(aPosition, 1.0); }`;
const I = `precision highp float; uniform float uN;
void main(){ vec2 p = gl_FragCoord.xy - 0.5 * uN; float v = (abs(p.x) < 6.0 && abs(p.y) < 6.0) ? 0.5 : 0.0;
  gl_FragColor = vec4(1.0 - v, v, 0.0, 1.0); }`;
const S = `precision highp float; uniform sampler2D uState; uniform float uN;
vec2 T(vec2 o){ return texture2D(uState, (gl_FragCoord.xy + o) / uN).rg; }
void main(){ vec2 c = T(vec2(0.0));
  vec2 lap = T(vec2(1.0, 0.0)) + T(vec2(-1.0, 0.0)) + T(vec2(0.0, 1.0)) + T(vec2(0.0, -1.0)) - 4.0 * c;
  float uvv = c.r * c.g * c.g;
  gl_FragColor = vec4(c.r + 0.2097 * lap.r - uvv + 0.037 * (1.0 - c.r), c.g + 0.105 * lap.g + uvv - 0.097 * c.g, 0.0, 1.0); }`;
function setup(){ createCanvas(N, N, WEBGL); pixelDensity(1); noLoop();
  const o = { format: %s, density: 1, textureFiltering: NEAREST, depth: false, antialias: false };
  A = createFramebuffer(o); B = createFramebuffer(o); init = createShader(V, I); sim = createShader(V, S);
  A.begin(); shader(init); init.setUniform('uN', N); noStroke(); plane(N, N); A.end(); }
function draw(){ for (let i = 0; i < 100; i++) { B.begin(); shader(sim); sim.setUniform('uState', A); sim.setUniform('uN', N);
    noStroke(); plane(N, N); B.end(); [A, B] = [B, A]; }
  A.loadPixels(); const s = %s;
  console.log('STATE', JSON.stringify(Array.from(A.pixels).filter((_, i) => i %% 4 < 2).map(v => +(v / s).toFixed(7)))); }"""

    def gs_ref(steps):
        N = 64
        y, x = np.mgrid[0:N, 0:N]
        v = np.where((np.abs(x + 0.5 - N / 2) < 6) & (np.abs(y + 0.5 - N / 2) < 6), 0.5, 0.0).astype(np.float32)
        u = (1 - v).astype(np.float32)
        f32 = np.float32

        def lap(q):
            p = np.pad(q, 1, mode="edge")
            return p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1] - 4 * q
        for _ in range(steps):
            uvv = u * v * v
            u, v = u + f32(0.2097) * lap(u) - uvv + f32(0.037) * (1 - u), v + f32(0.105) * lap(v) + uvv - f32(0.097) * v
        return u, v

    errs = {}
    for fmt, scale in (("FLOAT", "1"), ("UNSIGNED_BYTE", "255")):
        _, out = render(rd % (fmt, scale), d, "gs_" + fmt.lower())
        states = [np.array(json.loads(l[6:]), float).reshape(64, 64, 2) for l in out.splitlines() if l.startswith("STATE")]
        e = []
        for k, st in enumerate(states[:2]):
            u, v = gs_ref(100 * (k + 1))
            e.append(max(np.abs(st[..., 0] - u).max(), np.abs(st[..., 1] - v).max()))
        errs[fmt] = (e, float(states[-1][..., 1].max()))
    u200, v200 = gs_ref(200)
    check(len(errs["FLOAT"][0]) == 2 and max(errs["FLOAT"][0]) < 1e-5 and errs["UNSIGNED_BYTE"][0][-1] > 0.05,
          "GPU Gray-Scott by framebuffer ping-pong (64 x 64, 5-point Laplacian, clamped edges) against a NumPy float32 run of the same "
          f"update: FLOAT framebuffers agree to {errs['FLOAT'][0][0]:.1e} after 100 steps and {errs['FLOAT'][0][1]:.1e} after 200; the default "
          f"8-bit framebuffers drift by {errs['UNSIGNED_BYTE'][0][-1]:.3f} after 200 steps (peak v {errs['UNSIGNED_BYTE'][1]:.3f} vs {float(v200.max()):.3f}), "
          "so keep simulation state in FLOAT")

    flt = """function setup(){ createCanvas(120, 80, WEBGL); noLoop(); }
function draw(){ background(40, 90, 200); noStroke(); fill(250, 10, 0); ortho(); rect(-60, -40, 60, 80);
  const inv = createFilterShader(`precision highp float; varying vec2 vTexCoord; uniform sampler2D tex0;
    void main(){ vec4 c = texture2D(tex0, vTexCoord); gl_FragColor = vec4(1.0 - c.rgb, 1.0); }`);
  const swap = createFilterShader(`precision highp float; varying vec2 vTexCoord; uniform sampler2D tex0;
    void main(){ vec4 c = texture2D(tex0, vTexCoord); gl_FragColor = vec4(c.g, c.b, c.r, 1.0); }`);
  filter(inv); loadPixels(); const a = get(30, 40).slice(0, 3).join(','), b = get(90, 40).slice(0, 3).join(',');
  filter(swap); loadPixels(); console.log('FILT', a + ';' + b + ';' + get(30, 40).slice(0, 3).join(',')); }"""
    _, out = render(flt, d, "filters")
    fl = re.search(r"FILT (\S+)", out)
    builtin = """function setup(){ createCanvas(60, 40, WEBGL); noLoop(); }
function draw(){ background(200, 0, 0); filter(INVERT); }"""
    try:
        render(builtin, d, "filter_builtin")
        bmsg = "ran"
    except RuntimeError as e:
        bmsg = "'outColor' : undeclared identifier" if "'outColor' : undeclared identifier" in str(e) else "other error"
    check(fl and fl.group(1) == "5,245,255;215,165,55;245,255,5" and bmsg == "'outColor' : undeclared identifier",
          f"createFilterShader(): an invert shader gives 255 - c exactly and a channel swap then reads tex0 at the same pixel "
          f"({fl.group(1) if fl else None}). Built-in filter(INVERT) fails on a WebGL 1 context in p5 2.4 ({bmsg}): its base filter "
          "shader ends with OUT_COLOR.rgb *= outColor.a, and outColor is only declared under WEBGL2")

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
