// A dusty beam of sunlight under a skylight. It only ever adds light, fades
// towards the floor, and disappears when seen edge-on or from very close.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

void fragment() {
	float edge = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float near = smoothstep(1.0, 4.0, length(VERTEX));
	float dust = 0.85 + 0.15 * sin(UV.x * 25.0 + TIME * 0.4) * sin(UV.y * 9.0 - TIME * 0.3);
	ALBEDO = vec3(1.0, 0.88, 0.66) * pow(edge, 1.5) * near * dust * pow(1.0 - UV.y, 1.3) * 0.16;
}
