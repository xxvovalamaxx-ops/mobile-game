shader_type spatial;
render_mode unshaded, cull_disabled, skip_vertex_transform;
// The shadow of the trees nobody reaches: the pictures of hero_front_far, turned to the light instead of the eye.

global uniform vec3 beam_dir;
uniform sampler2D trees : repeat_disable, filter_linear_mipmap;

void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	vec3 right = normalize(vec3(beam_dir.z, 0.0, -beam_dir.x) + vec3(1e-4, 0.0, 0.0));
	VERTEX = (VIEW_MATRIX * vec4(root + right * VERTEX.x * MODEL_MATRIX[0].x + vec3(0.0, VERTEX.y * MODEL_MATRIX[1].y, 0.0), 1.0)).xyz;
	float cell = floor(INSTANCE_CUSTOM.x + 0.5);
	UV = cell < 2.5 ? vec2((cell + UV.x) * 0.25, UV.y) : vec2((3.0 + UV.x) * 0.25, (cell - 3.0 + UV.y) * 0.5);
}

void fragment() {
	if (texture(trees, UV).a < 0.45) {
		discard;
	}
}
