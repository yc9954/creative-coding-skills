# TouchDesigner: GLSL TOP whose pixel shader lives in an external .frag file (git-friendly)
#
# Run inside TouchDesigner (Text DAT > Run Script, or an MCP execute-python tool).
# Builds /project1/glsl_demo:
#   movie_src (Noise TOP stand-in; swap for Movie File In / Video Device In)
#     -> glsl1 (GLSL TOP, pixel shader = shaders/feedback_warp.frag via a synced Text DAT)
#     -> null1 -> out1
#   uniforms: vec0 = uParams (x = time seconds, y = warp amount, z = hue speed, w unused)
#
# Status: names checked against docs.derivative.ca + scripts/mock_td.py. Untested in TD.

import os

ROOT_PATH = '/project1'
NAME = 'glsl_demo'
# Copy examples/shaders/*.frag to <folder of your saved .toe>/shaders/ first.
# project.folder is the folder of the saved .toe.
SHADER_FILE = os.path.join(project.folder, 'shaders', 'feedback_warp.frag')

root = op(ROOT_PATH)
old = root.op(NAME)
if old is not None:
    old.destroy()
base = root.create(baseCOMP, NAME)

src = base.create(noiseTOP, 'movie_src')
src.nodeX, src.nodeY = 0, 0
src.par.outputresolution = 'custom'
src.par.resolutionw, src.par.resolutionh = 1280, 720
src.par.tz.expr = 'absTime.seconds * 0.1'

frag = base.create(textDAT, 'feedback_warp_frag')
frag.nodeX, frag.nodeY = 150, -150
if os.path.isfile(SHADER_FILE):
    frag.par.file = SHADER_FILE
    frag.par.syncfile = True          # live reload when the file changes on disk
else:
    debug('shader file not found, writing a placeholder:', SHADER_FILE)
    frag.text = ('layout(location = 0) out vec4 fragColor;\n'
                 'void main() { fragColor = TDOutputSwizzle(texture(sTD2DInputs[0], vUV.st)); }\n')

glsl = base.create(glslTOP, 'glsl1')
glsl.nodeX, glsl.nodeY = 150, 0
glsl.par.pixeldat = frag.path
glsl.inputConnectors[0].connect(src)
glsl.par.vec0name = 'uParams'
glsl.par.vec0valuex.expr = 'absTime.seconds'
glsl.par.vec0valuey = 0.02
glsl.par.vec0valuez = 0.1

null1 = base.create(nullTOP, 'null1')
null1.nodeX, null1.nodeY = 300, 0
null1.inputConnectors[0].connect(glsl)
null1.viewer = True
out1 = base.create(outTOP, 'out1')
out1.nodeX, out1.nodeY = 450, 0
out1.inputConnectors[0].connect(null1)

# Compile errors: glsl1.errors()/warnings(), the node's error flag, and an Info DAT pointed at
# glsl1 (Info DAT shows extra per-node info; whether it includes the full shader log is unverified).
info = base.create(infoDAT, 'glsl1_info')
info.nodeX, info.nodeY = 300, -150
info.par.op = glsl.path
debug('built', base.path, 'errors:', glsl.errors() or 'none yet (cooks next frame)')
