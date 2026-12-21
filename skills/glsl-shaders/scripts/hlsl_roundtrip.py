#!/usr/bin/env python3
"""Check GLSL -> HLSL ports by compiling the HLSL with the reference compilers and comparing pixels.

For each ShaderToy-style example:
  1. render the original GLSL with render.mjs (headless WebGL1)                         -> A
  2. glsl-to-hlsl.mjs -> .hlsl -> glslangValidator's HLSL front end (-D, ps entry `main`) -> SPIR-V
     -> spirv-cross back to GLSL ES 1.00 -> render.mjs                                   -> B
  3. A and B must match (mean |A-B| < 0.5 and 99.9th percentile <= 3 on 0..255).
The HLSL is never read by our own code after step 2, so a wrong port (wrong matrix order, unflipped
SV_Position) shows up as different pixels. Three such mistakes are run on purpose as negative
controls and must differ.

Blind spot, checked and printed every run: glslang lowers HLSL fmod to OpFMod (GLSL mod semantics),
not to Direct3D's truncating fmod, so "fmod in place of mod" cannot show up through this pipeline.
The translator still emits glsl_mod(); a small numeric check below shows why that matters.

The harness treats SV_Position as Direct3D does (origin top-left) by flipping gl_FragCoord.y in the
cross-compiled GLSL, and turns spirv-cross's $Global uniform struct back into plain uniforms.

usage: hlsl_roundtrip.py OUT_DIR [--size 256] [--time 2]
Needs glslangValidator, spirv-cross (apt: spirv-cross), node and render.mjs's deps.
"""
import re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
EX = HERE.parent / 'examples'
args = sys.argv[1:]
out_dir = Path(args[0]); out_dir.mkdir(parents=True, exist_ok=True)
size = int(args[args.index('--size') + 1]) if '--size' in args else 256
T = args[args.index('--time') + 1] if '--time' in args else '2'
tmp = Path(tempfile.mkdtemp(prefix='hlsl_rt_'))


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{r.stdout[-800:]}{r.stderr[-800:]}")
    return r.stdout


def render(frag, png):
    run(['node', str(HERE / 'render.mjs'), str(frag), '--out', str(png), '--size', f'{size}x{size}', '--time', T])
    return np.asarray(Image.open(png).convert('RGB'), dtype=np.float64)


def via_hlsl(src, name, *flags):
    h, spv, glsl = tmp / f'{name}.hlsl', tmp / f'{name}.spv', tmp / f'{name}.frag'
    run(['node', str(HERE / 'glsl-to-hlsl.mjs'), str(src), '--out', str(h), *flags])
    run(['glslangValidator', '-D', '-V', '-S', 'frag', '-e', 'main', str(h), '-o', str(spv)])
    s = run(['spirv-cross', str(spv), '--es', '--version', '100'])
    m = re.search(r'uniform _Global (_\d+);', s)
    if m:
        s = re.sub(r'struct _Global\s*\{[^}]*\};\s*', '', s).replace(m.group(0), '').replace(m.group(1) + '.', '')
    s = re.sub(r'^#version.*\n', '', s)
    s = s.replace('gl_FragCoord', 'vec4(gl_FragCoord.x, iResolution.y - gl_FragCoord.y, gl_FragCoord.zw)')
    glsl.write_text(s)
    return h, render(glsl, tmp / f'{name}.png')


def diff(a, b):
    d = np.abs(a - b)
    return d.mean(), np.percentile(d, 99.9)


fails, rows, results = 0, {}, {}
for src in sorted(EX.glob('*.frag')):
    n = src.stem
    if 'iChannel0' in src.read_text():      # glsl-to-hlsl.mjs leaves textures to hand-binding (Texture2D + SamplerState)
        print(f"SKIP {n:18s} samples iChannel0: the porter refuses textures, so this example has no HLSL check")
        continue
    a = render(src, tmp / f'{n}.glsl.png')
    h, b = via_hlsl(src, n)
    mean, p999 = diff(a, b)
    ok = mean < 0.5 and p999 <= 3
    fails += not ok
    results[n] = (mean, p999)
    print(f"{'OK  ' if ok else 'FAIL'} {n:18s} GLSL vs HLSL round trip: mean |diff| {mean:.3f}, 99.9th pct {p999:.1f} "
          f"({len(h.read_text().splitlines())} HLSL lines)")
    rows[n] = [a, b]

controls = [('sdf-2d-shapes', '--naive-mat', 'matrix product kept in GLSL order, mul(L, R)'),
            ('domain-warp-fbm', '--naive-mat', 'matrix product kept in GLSL order, mul(L, R)'),
            ('sdf-2d-shapes', '--no-flip', 'SV_Position used without flipping y')]
for n, fl, what in controls:
    _, c = via_hlsl(EX / f'{n}.frag', f'{n}{fl}', fl)
    mean, p999 = diff(rows[n][0], c)
    ok = mean > 2
    fails += not ok
    print(f"{'OK  ' if ok else 'FAIL'} negative control {n} {fl}: {what} -> mean |diff| {mean:.2f} (must be > 2)")
    rows.setdefault(n + fl, [rows[n][0], c])

# blind spot: which SPIR-V op does glslang's HLSL front end emit for fmod?
with tempfile.TemporaryDirectory() as td:
    src = Path(td) / 'm.hlsl'
    src.write_text('float4 main(float4 p : SV_Position) : SV_Target { return float4(fmod(p.x - 100.0, 7.0), 0, 0, 1); }\n')
    subprocess.run(['glslangValidator', '-D', '-V', '-S', 'frag', '-e', 'main', str(src), '-o', str(Path(td) / 'm.spv')],
                   check=True, capture_output=True)
    dis = subprocess.run(['spirv-dis', str(Path(td) / 'm.spv')], capture_output=True, text=True, check=True).stdout
op = 'OpFMod' if 'OpFMod' in dis else 'OpFRem' if 'OpFRem' in dis else 'neither'
x, y = -1.5, 1.0
print(f"note: glslang lowers HLSL fmod to {op}; Direct3D fmod({x}, {y}) = {np.fmod(x, y)}, GLSL mod = {x - y * np.floor(x / y)} "
      f"-> {'this pipeline cannot catch fmod-for-mod, keep glsl_mod()' if op == 'OpFMod' else 'fmod differs here too'}")

# sheet: rows = shaders; columns = GLSL | HLSL round trip | |diff| x 16 | broken port (control)
pick = [('raymarch-scene', None), ('sdf-2d-shapes', 'sdf-2d-shapes--naive-mat'), ('domain-warp-fbm', 'domain-warp-fbm--naive-mat'),
        ('sdf-2d-shapes', 'sdf-2d-shapes--no-flip')]
tile, gap = 160, 6
sheet = Image.new('RGB', (4 * tile + 3 * gap, len(pick) * tile + (len(pick) - 1) * gap), (255, 255, 255))
for r, (n, ctl) in enumerate(pick):
    a, b = rows[n]
    cols = [a, b, np.clip(np.abs(a - b) * 16, 0, 255), rows[ctl][1] if ctl else b]
    for c, im in enumerate(cols):
        sheet.paste(Image.fromarray(im.astype(np.uint8)).resize((tile, tile), Image.BILINEAR), (c * (tile + gap), r * (tile + gap)))
sheet.save(out_dir / 'hlsl-roundtrip.png')
print(f"wrote {out_dir / 'hlsl-roundtrip.png'}")
print('hlsl round trip: ALL PASSED' if not fails else f'hlsl round trip: {fails} FAILED')
sys.exit(1 if fails else 0)
