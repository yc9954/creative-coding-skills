# UNTESTED here (no Godot binary in this environment). Godot 4.x, GDScript.
# Attach to a MultiMeshInstance3D. Builds a MultiMesh of small spheres along a (2,3) torus knot and
# assigns bead.gdshader (which animates each instance on the GPU from INSTANCE_ID).
# Deterministic: positions come from math only; per-instance colour from a seeded RandomNumberGenerator.
extends MultiMeshInstance3D

@export var count := 240
@export var bead_radius := 0.12
@export var rng_seed := 7

func knot(t: float) -> Vector3:
	var r := 2.0 + 0.8 * cos(3.0 * t)
	return Vector3(r * cos(2.0 * t), 0.8 * sin(3.0 * t), r * sin(2.0 * t))

func _ready() -> void:
	var sphere := SphereMesh.new()
	sphere.radius = bead_radius
	sphere.height = bead_radius * 2.0
	sphere.radial_segments = 16
	sphere.rings = 8

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D   # set formats BEFORE instance_count
	mm.use_colors = true                           # per-instance colour -> COLOR in the shader
	mm.mesh = sphere
	mm.instance_count = count

	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	for i in count:
		var t := TAU * float(i) / float(count)
		var s := rng.randf_range(0.7, 1.6)
		var xf := Transform3D(Basis().scaled(Vector3.ONE * s), knot(t))
		mm.set_instance_transform(i, xf)
		mm.set_instance_color(i, Color.from_hsv(fmod(0.05 + 0.12 * rng.randf(), 1.0), 0.8, 1.0))
	multimesh = mm

	var mat := ShaderMaterial.new()
	mat.shader = load("res://bead.gdshader")
	mat.set_shader_parameter("pulse_speed", 2.0)
	material_override = mat

# Headless use (no window): run a script with `godot --headless -s res://tool.gd` or export with
# `godot --headless --export-release "Linux" build/knot.x86_64` (preset must exist in export_presets.cfg).
