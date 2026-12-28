// Fountain water: streaks run along each curved strip and fade at its edges.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

void fragment() {
	float edge = 1.0 - abs(UV.x * 2.0 - 1.0);
	float flow = UV.y * 5.0 - TIME * 3.2;
	float streak = 0.55 + 0.45 * sin(flow * 6.283 + sin(UV.x * 23.0) * 2.0);
	ALBEDO = vec3(0.90, 0.96, 0.98);
	ROUGHNESS = 0.2;
	ALPHA = edge * streak * mix(0.85, 0.25, UV.y);
}
