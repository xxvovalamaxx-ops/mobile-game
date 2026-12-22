shader_type spatial;
render_mode unshaded, cull_disabled, skip_vertex_transform;
// Trees in the mist: pictures (tools/models/front_trees.py) that turn to the eye about their trunks.
// Custom data: x = which picture, y = how deep in the mist, z = chance.

#include "res://src/shaders/street_light.gdshaderinc"

uniform sampler2D trees : repeat_disable, filter_linear_mipmap;

varying flat vec4 look;
varying float high;

void vertex() {
	look = INSTANCE_CUSTOM;
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - foot;
	vec3 right = normalize(vec3(to.z, 0.0, -to.x));
	vec3 at = foot + right * VERTEX.x * MODEL_MATRIX[0].x + vec3(0.0, VERTEX.y * MODEL_MATRIX[1].y, 0.0);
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
	// Three depths of mist: a grey trunk, a pale one, a shadow in the white. It lies thickest on the ground.
	float mist = 0.16 + 0.78 * smoothstep(0.0, 0.85, look.y);
	mist = clamp(mist + 0.30 * smoothstep(3.5, -0.3, high) * (0.4 + look.y), 0.0, 0.97);
	vec3 col = mix(vec3(0.030, 0.029, 0.023), vec3(0.085, 0.080, 0.045), t.r) * (0.8 + 0.5 * look.z);
	ALBEDO = mix(col, STREET_MIST, mist);
}
