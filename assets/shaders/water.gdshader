// Still garden water: two sets of ripples slide across each other, and the
// shiny surface mirrors the sky.
shader_type spatial;

uniform sampler2D ripples : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec3 shallow : source_color = vec3(0.05, 0.27, 0.30);
varying vec2 metres;

void vertex() {
	metres = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec3 a = texture(ripples, metres * 0.16 + TIME * vec2(0.012, 0.02)).rgb;
	vec3 b = texture(ripples, metres * 0.27 - TIME * vec2(0.018, 0.008)).rgb;
	NORMAL_MAP = (a + b) * 0.5;
	NORMAL_MAP_DEPTH = 0.45;
	ALBEDO = shallow;
	ROUGHNESS = 0.12;
	SPECULAR = 0.3;
}
