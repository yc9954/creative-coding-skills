// Godot 3.5 spatial shader for the gallery render of knot_beads.gd: same instance pulse and colour,
// lit, with a rim tint. Godot 3 names: hint_color (Godot 4: source_color), .shader (Godot 4: .gdshader).
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform float pulse_amount = 0.25;
uniform float phase_t = 0.0;
uniform float phase_step = 0.26;
uniform vec4 rim_tint : hint_color = vec4(0.4, 0.6, 1.0, 1.0);

varying vec3 v_color;

void vertex() {
	VERTEX *= 1.0 + pulse_amount * sin(phase_t - float(INSTANCE_ID) * phase_step);
	v_color = COLOR.rgb;
}

void fragment() {
	ALBEDO = v_color;
	METALLIC = 0.3;
	ROUGHNESS = 0.35;
	RIM = 0.5;
	RIM_TINT = 0.5;
	EMISSION = rim_tint.rgb * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0) * 0.4;
}
