// UNTESTED here (no Godot binary). Godot 4 spatial shader used by knot_multimesh.gd.
// Each MultiMesh instance pulses with a phase from INSTANCE_ID; colour comes from the instance colour
// (MultiMesh.use_colors = true), which we expect in vertex COLOR (check this on your Godot version:
// the spatial-shader reference only says "Color from vertices"), passed through a varying.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform float pulse_speed = 2.0;
uniform float pulse_amount : hint_range(0.0, 0.5) = 0.25;
uniform vec3 rim_tint : source_color = vec3(0.4, 0.6, 1.0);

varying vec3 v_color;

void vertex() {
	float phase = float(INSTANCE_ID) * 0.26;
	float pulse = 1.0 + pulse_amount * sin(TIME * pulse_speed - phase);
	VERTEX *= pulse;                 // model space: scales each bead about its own centre
	v_color = COLOR.rgb;
}

void fragment() {
	ALBEDO = v_color;
	METALLIC = 0.6;
	ROUGHNESS = 0.25;
	RIM = 0.4;
	RIM_TINT = 0.5;
	EMISSION = v_color * 0.08 + rim_tint * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * 0.3;
}
