shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Water that lets go of the broken roof and falls two storeys. One quad per drop, drawn out
// by its own speed. Custom data: x when it falls, y how far, z how often, w how bright.

uniform vec3 color : source_color = vec3(0.72, 0.80, 0.82);
varying float seen;

void vertex() {
	float t = fract(TIME * INSTANCE_CUSTOM.z + INSTANCE_CUSTOM.x) / INSTANCE_CUSTOM.z;
	float fall = 4.9 * t * t;
	float speed = 9.8 * t;
	seen = step(fall, INSTANCE_CUSTOM.y) * INSTANCE_CUSTOM.w;
	vec3 at = MODEL_MATRIX[3].xyz - vec3(0.0, fall, 0.0);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), CAMERA_POSITION_WORLD - at));
	// What an eye sees of a drop in a fiftieth of a second.
	vec3 p = at + side * VERTEX.x + vec3(0.0, VERTEX.y * clamp(speed * 0.022, 0.006, 0.20), 0.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	ALBEDO = color;
	ALPHA = seen * (1.0 - q.x * q.x) * (1.0 - abs(q.y));
}
