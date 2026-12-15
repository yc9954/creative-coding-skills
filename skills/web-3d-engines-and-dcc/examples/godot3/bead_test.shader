// Godot 3.5 (GLES3) spatial shader used by knot_beads.gd for the measured test renders.
// Unshaded, so a bead's centre pixel is its colour: COLOR in vertex() is the MultiMesh instance colour
// (MultiMesh.color_format = COLOR_FLOAT). Each instance is scaled about its own centre by a pulse whose
// phase comes from INSTANCE_ID; phase_t is set from the script instead of TIME so a frame is reproducible.
shader_type spatial;
render_mode unshaded, cull_back;

uniform float pulse_amount = 0.0;
uniform float phase_t = 0.0;
uniform float phase_step = 0.26;

varying vec3 v_color;

void vertex() {
	float pulse = 1.0 + pulse_amount * sin(phase_t - float(INSTANCE_ID) * phase_step);
	VERTEX *= pulse;
	v_color = COLOR.rgb;
}

void fragment() {
	ALBEDO = v_color;
}
