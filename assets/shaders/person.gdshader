// Moves a person's (or horse's) body and paints it.
//
// "moves" holds the position of every bone in every frame, one row per frame.
// Each corner of the body follows up to four bones, listed in CUSTOM0 with
// their strengths in CUSTOM1.
shader_type spatial;
render_mode cull_disabled;

uniform sampler2D moves : filter_nearest, repeat_disable;
uniform sampler2D weave : filter_linear_mipmap, repeat_enable;

// Set separately for every person. now and before: the exact row to show.
instance uniform float now = 0.0;
instance uniform float before = 0.0;
instance uniform float fade = 0.0;      // How much of "before" still shows.

varying float kind;

mat4 bone(int which, int row) {
	vec4 x = texelFetch(moves, ivec2(which * 3, row), 0);
	vec4 y = texelFetch(moves, ivec2(which * 3 + 1, row), 0);
	vec4 z = texelFetch(moves, ivec2(which * 3 + 2, row), 0);
	return transpose(mat4(x, y, z, vec4(0.0, 0.0, 0.0, 1.0)));
}

mat4 pose(vec4 bones, vec4 pull, float row) {
	int low = int(row);
	float blend = fract(row);
	mat4 sum = mat4(0.0);
	for (int i = 0; i < 4; i++) {
		if (pull[i] > 0.01) {
			int which = int(bones[i] + 0.5);
			sum += pull[i] * (bone(which, low) * (1.0 - blend) + bone(which, low + 1) * blend);
		}
	}
	return sum;
}

void vertex() {
	mat4 body = pose(CUSTOM0, CUSTOM1, now);
	if (fade > 0.01) {
		body = body * (1.0 - fade) + pose(CUSTOM0, CUSTOM1, before) * fade;
	}
	VERTEX = (body * vec4(VERTEX, 1.0)).xyz / max(body[3][3], 0.001);
	NORMAL = normalize(mat3(body) * NORMAL);
	// Models are built facing +Z, but everything in Godot moves towards -Z.
	VERTEX.xz = -VERTEX.xz;
	NORMAL.xz = -NORMAL.xz;
	kind = UV2.x;
}

void fragment() {
	// kind: 0 cloth, 1 skin, 2 hair.
	float cloth = 1.0 - clamp(kind, 0.0, 1.0);
	ALBEDO = COLOR.rgb * mix(1.0, texture(weave, UV * 1.7).r, cloth);
	ROUGHNESS = mix(0.55, 0.92, cloth);
	SPECULAR = mix(0.4, 0.2, cloth);
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
