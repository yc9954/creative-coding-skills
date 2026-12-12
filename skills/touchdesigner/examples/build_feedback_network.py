# TouchDesigner network builder: noise -> feedback loop -> level -> out
#
# HOW TO RUN (inside TouchDesigner, nothing here runs outside TD):
#   a) paste into a Text DAT, right-click > Run Script   (or op('text1').run())
#   b) or send the whole file through an MCP "execute python" tool
#      (touchdesigner-mcp: execute_python_script, Derivative TDMCP: execute_code)
#
# Builds /project1/fb_demo (a Base COMP) containing:
#   noise1 -> feedback1 -> transform1 -> level_decay --+
#   noise1 --------------------------------------------+-> comp1 (maximum) -> null_fb (feedback target)
#   null_fb -> level_out -> null_out -> out1
#
# Status: TD API usage checked against docs.derivative.ca and against scripts/mock_td.py
# (parameter-name whitelist). It has NOT been run in a real TouchDesigner.

ROOT_PATH = '/project1'      # where to build; change if your project root differs
NAME = 'fb_demo'
W, H = 1280, 720

root = op(ROOT_PATH)
old = root.op(NAME)
if old is not None:
    old.destroy()            # idempotent: rebuild from scratch each run

base = root.create(baseCOMP, NAME)
base.nodeX, base.nodeY = 0, 0
base.color = (0.2, 0.35, 0.5)


def make(op_type, name, x, y, **pars):
    """Create an operator inside `base`, place it, set constant parameters."""
    o = base.create(op_type, name)
    o.nodeX, o.nodeY = x, y
    for key, value in pars.items():
        setattr(o.par, key, value)   # same as o.par.<key> = value (constant mode)
    return o


def wire(src, dst, dst_input=0):
    """Connect src output 0 -> dst input `dst_input`."""
    dst.inputConnectors[dst_input].connect(src)


# --- source -----------------------------------------------------------------
noise = make(noiseTOP, 'noise1', 0, 0,
             type='simplex3d', period=2.5, harmon=3, amp=1.0, mono=True,
             outputresolution='custom', resolutionw=W, resolutionh=H)
noise.par.tz.expr = 'absTime.seconds * 0.15'          # animate through 3D noise

# Sparse the noise so trails are visible: crush everything below ~0.6
sparse = make(levelTOP, 'level_sparse', 150, 0, blacklevel=0.6, contrast=1.5)
wire(noise, sparse)

# --- feedback loop -----------------------------------------------------------
# Feedback TOP: its input only sets resolution/format and is shown on reset;
# while active it outputs the previous frame of its Target TOP (par 'top').
fb = make(feedbackTOP, 'feedback1', 300, -150)
wire(sparse, fb)

xf = make(transformTOP, 'transform1', 450, -150, sx=1.01, sy=1.01, rotate=0.4)
wire(fb, xf)

decay = make(levelTOP, 'level_decay', 600, -150, opacity=0.95)
wire(xf, decay)

comp = make(compositeTOP, 'comp1', 750, 0, operand='maximum')
comp.setInputs([sparse, decay])                      # multi-input: set all at once

null_fb = make(nullTOP, 'null_fb', 900, 0)
wire(comp, null_fb)

fb.par.top = null_fb.path                             # close the loop

# --- output ------------------------------------------------------------------
look = make(levelTOP, 'level_out', 1050, 0, gamma1=1.2)
wire(null_fb, look)

null_out = make(nullTOP, 'null_out', 1200, 0)
wire(look, null_out)
null_out.viewer = True

out = make(outTOP, 'out1', 1350, 0)                  # exposes the result on the COMP's output
wire(null_out, out)

debug('built', base.path, [c.name for c in base.children])
