# TouchDesigner network builder: audio-reactive instancing (spectrum bars)
#
# Run inside TouchDesigner (Text DAT > Run Script, or an MCP execute-python tool).
#
# Builds /project1/audio_bars:
#   audiodevicein1 -> mono (Math CHOP, avg) -> spectrum1 (Audio Spectrum, 32 bins)
#        -> bars_chop (Script CHOP: tx ty tz sy r g b per bar) -> null_inst
#   mono -> level (Analyze CHOP, RMS power) -> null_level  (one loudness channel)
#   geo1 (Geometry COMP, box SOP inside, instanced from null_inst) + cam1 + light1
#   render1 (Render TOP) -> null_out -> out1
#
# No audio device? Set audiodevicein1's Active off and swap in an Audio File In CHOP.
# Status: parameter names verified against docs.derivative.ca + scripts/mock_td.py.
# Not run in a real TouchDesigner.

ROOT_PATH = '/project1'
NAME = 'audio_bars'
BARS = 32

root = op(ROOT_PATH)
old = root.op(NAME)
if old is not None:
    old.destroy()
base = root.create(baseCOMP, NAME)


def make(parent_comp, op_type, name, x, y, **pars):
    o = parent_comp.create(op_type, name)
    o.nodeX, o.nodeY = x, y
    for key, value in pars.items():
        setattr(o.par, key, value)
    return o


def wire(src, dst, dst_input=0):
    dst.inputConnectors[dst_input].connect(src)


# --- audio analysis (CHOPs) ---------------------------------------------------
adi = make(base, audiodeviceinCHOP, 'audiodevicein1', 0, 0, active=True)

mono = make(base, mathCHOP, 'mono', 150, 0, chanop='avg')        # stereo -> 1 channel
wire(adi, mono)

spec = make(base, audiospectrumCHOP, 'spectrum1', 300, 0,
            mode='visual', frequencylog=1, highfreqboost=1.0,
            outputmenu='setmanually', outlength=BARS)
wire(mono, spec)

level = make(base, analyzeCHOP, 'level', 300, -150, function='rmspower')
wire(mono, level)
lag = make(base, lagCHOP, 'lag_level', 450, -150, lag1=0.02, lag2=0.3)  # fast attack, slow release
wire(level, lag)
make(base, nullCHOP, 'null_level', 600, -150)
wire(lag, base.op('null_level'))

# --- spectrum -> per-instance channels (Script CHOP) ---------------------------
cb = make(base, textDAT, 'bars_callbacks', 450, 150)
cb.text = '''import numpy as np

BARS = %d
SPACING = 0.25
GAIN = 40.0

def onCook(scriptOp):
    scriptOp.clear()
    spec = scriptOp.inputs[0] if scriptOp.inputs else None
    if spec is None or spec.numChans == 0 or spec.numSamples < 2:
        mags = np.zeros(BARS, dtype=np.float32)
    else:
        raw = spec.numpyArray()[0]                       # first channel
        src_x = np.linspace(0.0, 1.0, len(raw))
        mags = np.interp(np.linspace(0.0, 1.0, BARS), src_x, raw).astype(np.float32)
    scriptOp.numSamples = BARS
    x = (np.arange(BARS) - (BARS - 1) / 2.0) * SPACING
    h = 0.05 + np.clip(mags * GAIN, 0.0, 6.0)
    t = np.linspace(0.0, 1.0, BARS)
    cols = {
        'tx': x, 'ty': h * 0.5, 'tz': np.zeros(BARS), 'sy': h,
        'r': 0.3 + 0.7 * t, 'g': 0.2 + 0.5 * np.clip(h / 3.0, 0.0, 1.0), 'b': 1.0 - 0.7 * t,
    }
    for name, values in cols.items():
        c = scriptOp.appendChan(name)
        c.vals = [float(v) for v in values]
    return
''' % BARS

bars = make(base, scriptCHOP, 'bars_chop', 450, 0)
bars.par.callbacks = cb.path
wire(spec, bars)
null_inst = make(base, nullCHOP, 'null_inst', 600, 0)
wire(bars, null_inst)

# --- 3D scene (COMPs) ------------------------------------------------------------
geo = make(base, geometryCOMP, 'geo1', 750, 0)
for child in list(geo.children):        # drop whatever default geometry the COMP came with
    child.destroy()
box = geo.create(boxSOP, 'box1')
box.par.sizex, box.par.sizey, box.par.sizez = 0.2, 1.0, 0.2   # unit height: sy scales it
box.render = True
box.display = True

geo.par.instancing = True
geo.par.instanceop = null_inst.path
geo.par.instancetx = 'tx'
geo.par.instancety = 'ty'
geo.par.instancetz = 'tz'
geo.par.instancesy = 'sy'
geo.par.instancecolorop = null_inst.path
geo.par.instancer = 'r'
geo.par.instanceg = 'g'
geo.par.instanceb = 'b'

mat = make(base, phongMAT, 'phong1', 750, -150)
geo.par.material = mat.path

cam = make(base, cameraCOMP, 'cam1', 750, 150, tz=9, ty=1.5)
light = make(base, lightCOMP, 'light1', 750, 300, tz=5, ty=4)

render = make(base, renderTOP, 'render1', 900, 0,
              camera=cam.path, geometry=geo.path, lights=light.path,
              outputresolution='custom', resolutionw=1920, resolutionh=1080)
null_out = make(base, nullTOP, 'null_out', 1050, 0)
wire(render, null_out)
null_out.viewer = True
out = make(base, outTOP, 'out1', 1200, 0)
wire(null_out, out)

# Loudness also drives the camera distance (expression, evaluated every cook)
cam.par.tz.expr = "9 - 3 * op('null_level')[0]"

debug('built', base.path)
