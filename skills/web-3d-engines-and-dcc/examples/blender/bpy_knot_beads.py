# Blender Python (bpy): procedural mesh from code + a Geometry Nodes tree built from Python, then a
# low-sample Cycles CPU render. Deterministic (fixed seeds, no time). Runs two ways:
#   blender -b --factory-startup -P bpy_knot_beads.py -- --out /tmp/knot.png       (Blender binary)
#   python bpy_knot_beads.py --out /tmp/knot.png       (pip install bpy; Python must match the wheel)
# Prints the evaluated vertex count and checks it against the expected count from the node graph.
import math, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
def opt(name, default):
    return argv[argv.index('--' + name) + 1] if '--' + name in argv else default
OUT, W, H = opt('out', '/tmp/knot.png'), int(opt('w', 640)), int(opt('h', 480))
SAMPLES = int(opt('samples', 24))
N, P, Q = 240, 2, 3                         # points along a (2,3) torus knot (trefoil)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- 1) procedural mesh straight from Python data (vertices + edges, no faces) ----
verts = []
for i in range(N):
    t = 2 * math.pi * i / N
    r = 2.0 + 0.8 * math.cos(Q * t)
    verts.append((r * math.cos(P * t), r * math.sin(P * t), 0.8 * math.sin(Q * t)))
edges = [(i, (i + 1) % N) for i in range(N)]
mesh = bpy.data.meshes.new('knot')
mesh.from_pydata(verts, edges, [])
mesh.update()
obj = bpy.data.objects.new('knot', mesh)
scene.collection.objects.link(obj)

def material(name, rgb, metallic, rough):
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True     # 5.x: node tree exists by default (use_nodes deprecated)
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    return m
tube_mat = material('tube', (0.05, 0.08, 0.2), 0.0, 0.35)
bead_mat = material('bead', (1.0, 0.45, 0.1), 0.6, 0.25)

# ---- 2) Geometry Nodes tree built in code: edges -> tube, points -> random-scaled bead instances ----
ng = bpy.data.node_groups.new('KnotBeads', 'GeometryNodeTree')
ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
nodes, links = ng.nodes, ng.links
def node(kind, x, **props):
    n = nodes.new(kind); n.location = (x, 0)
    for k, v in props.items(): setattr(n, k, v)
    return n
gin, gout = node('NodeGroupInput', -800), node('NodeGroupOutput', 800)
to_curve = node('GeometryNodeMeshToCurve', -500)
profile = node('GeometryNodeCurvePrimitiveCircle', -500)
profile.inputs['Resolution'].default_value = 12
profile.inputs['Radius'].default_value = 0.12
tube = node('GeometryNodeCurveToMesh', -200)
tube_m = node('GeometryNodeSetMaterial', 100); tube_m.inputs['Material'].default_value = tube_mat
to_pts = node('GeometryNodeMeshToPoints', -500)
sel = node('FunctionNodeCompare', -800, data_type='INT', operation='EQUAL')   # every 4th point
idx, mod = node('GeometryNodeInputIndex', -1100), node('ShaderNodeMath', -950, operation='MODULO')
mod.inputs[1].default_value = 4
ico = node('GeometryNodeMeshIcoSphere', -500)
ico.inputs['Radius'].default_value = 1.0; ico.inputs['Subdivisions'].default_value = 3
rnd = node('FunctionNodeRandomValue', -500, data_type='FLOAT')
rnd.inputs['Min'].default_value, rnd.inputs['Max'].default_value = 0.14, 0.26
rnd.inputs['Seed'].default_value = 7
inst = node('GeometryNodeInstanceOnPoints', -200)
real = node('GeometryNodeRealizeInstances', 100)
smooth = node('GeometryNodeSetShadeSmooth', 300)
bead_m = node('GeometryNodeSetMaterial', 450); bead_m.inputs['Material'].default_value = bead_mat
join = node('GeometryNodeJoinGeometry', 600)

links.new(gin.outputs['Geometry'], to_curve.inputs['Mesh'])
links.new(to_curve.outputs['Curve'], tube.inputs['Curve'])
links.new(profile.outputs['Curve'], tube.inputs['Profile Curve'])
links.new(tube.outputs['Mesh'], tube_m.inputs['Geometry'])
links.new(idx.outputs['Index'], mod.inputs[0])
links.new(mod.outputs['Value'], sel.inputs['A'])           # 5.x: sockets match data_type (A, B); B defaults to 0
links.new(gin.outputs['Geometry'], to_pts.inputs['Mesh'])
links.new(sel.outputs['Result'], to_pts.inputs['Selection'])
links.new(to_pts.outputs['Points'], inst.inputs['Points'])
links.new(ico.outputs['Mesh'], inst.inputs['Instance'])
links.new(rnd.outputs['Value'], inst.inputs['Scale'])
links.new(inst.outputs['Instances'], real.inputs['Geometry'])
links.new(real.outputs['Geometry'], smooth.inputs['Geometry'])
links.new(smooth.outputs['Geometry'], bead_m.inputs['Geometry'])
links.new(tube_m.outputs['Geometry'], join.inputs['Geometry'])
links.new(bead_m.outputs['Geometry'], join.inputs['Geometry'])
links.new(join.outputs['Geometry'], gout.inputs['Geometry'])
obj.modifiers.new('KnotBeads', 'NODES').node_group = ng

# ---- 3) check the evaluated result (what the renderer will see) ----
deps = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(deps).to_mesh()
n_beads = N // 4
expected = N * 12 + n_beads * 162           # tube ring per point (cyclic) + ico: Subdivisions 1 = 12, 2 = 42, 3 = 162 verts
print(f'evaluated verts {len(ev.vertices)} (expected {expected}), faces {len(ev.polygons)}, beads {n_beads}')
ok = len(ev.vertices) == expected
obj.evaluated_get(deps).to_mesh_clear()

# ---- 4) camera, lights, world, Cycles CPU ----
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scene.collection.objects.link(cam); scene.camera = cam
cam.location = Vector((0, -7.0, 5.5))
cam.rotation_euler = (-cam.location).to_track_quat('-Z', 'Y').to_euler()   # look at origin
for name, loc, power, size in [('key', (4, -5, 6), 2500, 4), ('fill', (-6, -3, 2), 500, 4), ('rim', (-3, 6, 4), 1500, 2)]:
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
    L.data.energy, L.data.size, L.location = power, size, loc
    L.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()   # lights shine along -Z
    scene.collection.objects.link(L)
scene.world = bpy.data.worlds.new('w')
if scene.world.node_tree is None: scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.025, 0.04, 1)
scene.render.engine = 'CYCLES'
scene.view_settings.view_transform = 'Standard'   # predictable contrast for the image check
scene.cycles.device, scene.cycles.samples, scene.cycles.seed = 'CPU', SAMPLES, 1
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = W, H, 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
sys.exit(0 if ok else 1)
