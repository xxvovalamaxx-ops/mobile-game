shader_type spatial;
render_mode unshaded, cull_disabled, skip_vertex_transform;
// Trees in the mist: pictures (tools/models/front_trees.py) that turn to the eye about their trunks.
// Custom data: x = which picture, y = how deep in the mist, z = chance.

#include "res://src/shaders/street_light.gdshaderinc"

uniform sampler2D trees : repeat_disable, filter_linear_mipmap;

varying flat vec4 look;
varying float high;
varying flat vec2 foot;

void vertex() {
	look = INSTANCE_CUSTOM;
	vec3 root = MODEL_MATRIX[3].xyz;
	foot = root.xz;
	vec3 to = CAMERA_POSITION_WORLD - root;
	vec3 right = normalize(vec3(to.z, 0.0, -to.x));
	vec3 at = root + right * VERTEX.x * MODEL_MATRIX[0].x + vec3(0.0, VERTEX.y * MODEL_MATRIX[1].y, 0.0);
	high = at.y;
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	float cell = floor(look.x + 0.5);
	vec2 uv = vec2(UV.x, UV.y);
	UV = cell < 2.5 ? vec2((cell + uv.x) * 0.25, uv.y) : vec2((3.0 + uv.x) * 0.25, (cell - 3.0 + uv.y) * 0.5);
}

void fragment() {
	vec4 t = texture(trees, UV, -1.2);
	if (t.a < 0.28) {
		discard;
	}
	float mist = max(street_mist(vec3(foot.x, high, foot.y)), 0.0);
	vec3 col = mix(vec3(0.030, 0.029, 0.023), vec3(0.085, 0.080, 0.045), t.r) * (0.8 + 0.5 * look.z) * sky_left;
	ALBEDO = mix(col, mist_tone(), mist);
	if (real_sky > 0.5) {
		// Bark and the last leaves, by the sky over the wood and by the beam: full on the trees that face it, a rim
		// and a little through the leaves on those that stand before it.
		vec3 d = normalize(vec3(foot.x, high, foot.y) - CAMERA_POSITION_WORLD);
		float up = clamp(high / 14.0, 0.0, 1.0);
		vec3 skin = mix(vec3(0.050, 0.046, 0.036), vec3(0.150, 0.128, 0.056), t.r) * (0.8 + 0.5 * look.z);
		float faces = 0.5 - 0.5 * dot(normalize(d.xz + vec2(1e-5)), normalize(beam_dir.xz + vec2(1e-5)));
		vec3 lit = sky_card(vec3(-d.x, 0.6, -d.z)) * mix(0.30, 0.80, up) + beam_light * (0.08 + 0.50 * faces * faces) * mix(0.15, 1.0, up * up) * (0.4 + 0.9 * t.r);
		ALBEDO = mix(skin * lit, mist_shine(d), mist);
	}
}
