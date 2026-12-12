# TouchDesigner network builder: table-projection output chain (Le Petit Chef style)
#
# Run inside TouchDesigner (Text DAT > Run Script, or an MCP execute-python tool).
#
# Builds /project1/table_out:
#   content_in (Select TOP, points at your show content; test grid by default)
#     -> fit (Transform TOP: global scale/offset trim of the content)
#     -> mask (GLSL TOP: rounded-rect / ellipse table mask with soft edge)
#     -> comp_mask (multiply) -> keystone (Corner Pin TOP, fine trim)
#     -> null_projector -> window1 (Window COMP, NOT opened automatically)
#   perform1 (Perform CHOP) -> null_perf  for fps / dropped frames / GPU memory
#
# Optional: LOAD_PALETTE = True tries to find kantanMapper.tox / stoner.tox under
# app.paletteFolder and load them next to the chain (manual setup still required).
#
# Status: names checked against docs.derivative.ca + scripts/mock_td.py. Untested in TD.

import os

ROOT_PATH = '/project1'
NAME = 'table_out'
PROJ_W, PROJ_H = 1920, 1080      # projector native resolution (match EDID / output)
DISPLAY_INDEX = 1                # which display the projector is on (0 = primary)
SHADER_DIR = ''                  # folder holding table_grid.frag / table_mask.frag; '' = inline fallback
LOAD_PALETTE = False

root = op(ROOT_PATH)
old = root.op(NAME)
if old is not None:
    old.destroy()
base = root.create(baseCOMP, NAME)


def make(op_type, name, x, y, **pars):
    o = base.create(op_type, name)
    o.nodeX, o.nodeY = x, y
    for key, value in pars.items():
        setattr(o.par, key, value)
    return o


def wire(src, dst, dst_input=0):
    dst.inputConnectors[dst_input].connect(src)


def shader_dat(name, filename, fallback, x, y):
    """Text DAT holding a GLSL pixel shader; synced to an external file when SHADER_DIR is set."""
    d = make(textDAT, name, x, y)
    path = os.path.join(SHADER_DIR, filename) if SHADER_DIR else ''
    if path and os.path.isfile(path):
        d.par.file = path
        d.par.syncfile = True     # edits on disk reload live; edits in TD write back
    else:
        d.text = fallback
    return d


GRID_FALLBACK = '''uniform vec4 uParams;   // x = time (s)
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = vUV.st * res;
    float g = step(fract(p.x / 80.0), 0.03) + step(fract(p.y / 80.0), 0.03);
    vec3 c = mix(vec3(0.05), vec3(1.0), clamp(g, 0.0, 1.0));
    c += 0.25 * vec3(vUV.st, 0.5 + 0.5 * sin(uParams.x));
    fragColor = TDOutputSwizzle(vec4(c, 1.0));
}
'''

MASK_FALLBACK = '''uniform vec4 uMask;     // x,y = half size (0..0.5 of frame), z = corner radius, w = feather
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = (vUV.st - 0.5) * res / res.y;          // aspect-correct, centred
    vec2 halfSize = uMask.xy * vec2(res.x / res.y, 1.0);
    vec2 q = abs(p) - halfSize + uMask.z;
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - uMask.z;
    float m = 1.0 - smoothstep(-uMask.w, 0.0, d);
    fragColor = TDOutputSwizzle(vec4(vec3(m), 1.0));
}
'''

# --- test content (replace with your show) ------------------------------------
grid_dat = shader_dat('table_grid_frag', 'table_grid.frag', GRID_FALLBACK, -300, 150)
grid = make(glslTOP, 'test_grid', -150, 150, pixeldat=grid_dat.path,
            outputresolution='custom', resolutionw=PROJ_W, resolutionh=PROJ_H)
grid.par.vec0name = 'uParams'
grid.par.vec0valuex.expr = 'absTime.seconds'

content = make(selectTOP, 'content_in', 0, 0)
content.par.top = grid.path        # point this at your real content TOP later

fit = make(transformTOP, 'fit', 150, 0, sx=1.0, sy=1.0)   # global trim of content scale/offset
wire(content, fit)

# --- table mask ------------------------------------------------------------------
mask_dat = shader_dat('table_mask_frag', 'table_mask.frag', MASK_FALLBACK, 0, -300)
mask = make(glslTOP, 'table_mask', 150, -150, pixeldat=mask_dat.path,
            outputresolution='custom', resolutionw=PROJ_W, resolutionh=PROJ_H)
mask.par.vec0name = 'uMask'
mask.par.vec0valuex, mask.par.vec0valuey = 0.45, 0.40   # table half-extents
mask.par.vec0valuez, mask.par.vec0valuew = 0.05, 0.02   # corner radius, feather

comp = make(compositeTOP, 'comp_mask', 300, 0, operand='multiply')
comp.setInputs([fit, mask])

# --- keystone trim + projector output -----------------------------------------
# Prefer fixing geometry physically (lens shift, mount). Corner Pin is the last 2D trim;
# Stoner (grid warp) or camSchnappr (3D calibration) replace it for non-flat surfaces.
keystone = make(cornerpinTOP, 'keystone', 450, 0)
wire(comp, keystone)

null_proj = make(nullTOP, 'null_projector', 600, 0)
wire(keystone, null_proj)
null_proj.viewer = True

win = make(windowCOMP, 'window1', 750, 0,
           winop=null_proj.path, size='custom', winw=PROJ_W, winh=PROJ_H,
           borders=False, justifyoffsetto='specifydisplay', display=DISPLAY_INDEX,
           justifyh='left', justifyv='top', cursorvisible='nocursor',
           vsyncmode='enabled')
# win.par.winopen.pulse()    # open on demand (or use Perform mode for the show)

# --- monitoring -------------------------------------------------------------------
perf = make(performCHOP, 'perform1', 600, -200)
nperf = make(nullCHOP, 'null_perf', 750, -200)
wire(perf, nperf)

# --- optional: drop palette mapping tools next to the chain --------------------------
if LOAD_PALETTE:
    wanted = {'kantanMapper.tox': None, 'stoner.tox': None}
    for folder, _dirs, files in os.walk(app.paletteFolder):
        for f in files:
            if f in wanted and wanted[f] is None:
                wanted[f] = os.path.join(folder, f)
    y = 300
    for fname, fpath in wanted.items():
        if fpath:
            comp_loaded = base.loadTox(fpath)
            comp_loaded.nodeX, comp_loaded.nodeY = 450, y
            y += 150
        else:
            debug('palette component not found:', fname, '(drag it from the Palette > Mapping instead)')

debug('built', base.path, '- open window1 (winopen pulse) or set it as Perform window')
