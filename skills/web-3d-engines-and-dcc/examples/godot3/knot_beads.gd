# Godot 3.5 port of ../godot/knot_multimesh.gd, run as a script with no scene:
#   xvfb-run -a godot3 --path . --video-driver GLES3 --audio-driver Dummy --resolution 640x480 \
#       -s knot_beads.gd --  OUT.png MODE SEED [PHASE_T]
# MODE: piece (lit, perspective), flat (unshaded, top-down orthographic), pulse (flat + INSTANCE_ID
# pulse), nocolor (flat with MultiMesh colours switched off: the control).
# Prints one "BEAD i x z scale r g b" line per instance so a checker can find every bead in the image.
extends SceneTree

const COUNT = 96
const BEAD_RADIUS = 0.12
const ORTHO_SIZE = 7.0          # visible height in world units (Camera.keep_aspect = KEEP_HEIGHT)

var frames = 0
var out_path = "/tmp/knot_beads.png"
var mode = "piece"

func knot(t):
	var r = 2.0 + 0.8 * cos(3.0 * t)
	return Vector3(r * cos(2.0 * t), 0.8 * sin(3.0 * t), r * sin(2.0 * t))

func _init():
	var args = OS.get_cmdline_args()
	var user = []
	var after = false
	for a in args:
		if after: user.append(a)
		elif a == "--": after = true
	if user.size() > 0: out_path = user[0]
	if user.size() > 1: mode = user[1]
	var seed_value = 7
	if user.size() > 2: seed_value = int(user[2])
	var phase_t = 0.0
	if user.size() > 3: phase_t = float(user[3])

	var sphere = SphereMesh.new()
	sphere.radius = BEAD_RADIUS
	sphere.height = BEAD_RADIUS * 2.0
	sphere.radial_segments = 32
	sphere.rings = 16

	var mm = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D     # formats first: they can't change once instances exist
	if mode != "nocolor":
		mm.color_format = MultiMesh.COLOR_FLOAT
	mm.mesh = sphere
	mm.instance_count = COUNT

	var rng = RandomNumberGenerator.new()
	rng.seed = seed_value
	for i in range(COUNT):
		var t = TAU * float(i) / float(COUNT)
		var s = rng.randf_range(0.8, 1.6)
		var c = Color.from_hsv(fmod(0.55 + 0.35 * rng.randf(), 1.0), 0.8, 1.0)
		var p = knot(t)
		mm.set_instance_transform(i, Transform(Basis().scaled(Vector3.ONE * s), p))
		if mode != "nocolor":
			mm.set_instance_color(i, c)
		print("BEAD %d %.6f %.6f %.6f %.6f %.6f %.6f" % [i, p.x, p.z, s, c.r, c.g, c.b])

	var mmi = MultiMeshInstance.new()
	mmi.multimesh = mm
	var mat = ShaderMaterial.new()
	mat.shader = load("res://bead_lit.shader" if mode == "piece" else "res://bead_test.shader")
	mat.set_shader_param("phase_t", phase_t)
	if mode == "pulse": mat.set_shader_param("pulse_amount", 0.25)
	mmi.material_override = mat
	root.add_child(mmi)

	var env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.04, 0.04, 0.06) if mode == "piece" else Color(0, 0, 0)
	var we = WorldEnvironment.new()
	we.environment = env
	root.add_child(we)

	var cam = Camera.new()
	if mode == "piece":
		cam.fov = 40.0
		cam.transform = Transform(Basis(), Vector3(0, 6.5, 7.5)).looking_at(Vector3.ZERO, Vector3.UP)
		var sun = DirectionalLight.new()
		sun.transform = Transform(Basis(), Vector3.ZERO).looking_at(Vector3(-1, -2, -1.5), Vector3.UP)
		root.add_child(sun)
		env.ambient_light_color = Color(0.25, 0.25, 0.32)
	else:
		cam.projection = Camera.PROJECTION_ORTHOGONAL
		cam.size = ORTHO_SIZE
		cam.transform = Transform(Basis(), Vector3(0, 10, 0)).looking_at(Vector3.ZERO, Vector3(0, 0, -1))
	cam.current = true
	root.add_child(cam)

func _idle(_delta):
	frames += 1
	if frames == 4:
		var img = root.get_texture().get_data()
		img.flip_y()                    # viewport textures come back bottom-up in Godot 3
		img.save_png(out_path)
		print("SAVED %s %dx%d" % [out_path, img.get_width(), img.get_height()])
		quit()
	return false
