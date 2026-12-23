shader_type spatial;
render_mode unshaded, shadows_disabled;
// What is outside the apartment's windows: a white morning and the crowns of the trees that have
// grown up to this floor (tools/models/living_view.py). A card in the window, looked up along the
// ray to where it would really be, so that near boughs slide across far ones as you walk.

uniform sampler2D far_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D near_tex : source_color, repeat_enable, filter_linear_mipmap;
global uniform vec3 sky_left;             // night.gd: 1 by day
uniform float energy = 2.1;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 ray = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), wnrm));
	float into = max(-dot(ray, wnrm), 0.18);
	vec2 slope = vec2(dot(ray, side), ray.y) / into;
	vec2 here = vec2(dot(wpos, side), wpos.y - 4.7);
	float air = sin(TIME * 0.43) * 0.6 + sin(TIME * 0.71 + 1.0) * 0.4;
	vec2 far = (here + slope * 9.0) / 17.0;
	vec3 col = texture(far_tex, vec2(far.x + 0.17 + far.y * air * 0.003, clamp(0.40 - far.y, 0.02, 0.98)), 1.0).rgb;
	vec2 near = (here + slope * 0.9) / 2.0;
	near.x += air * 0.006 * (near.y + 0.6);
	vec4 bough = texture(near_tex, vec2(near.x + 0.55, clamp(0.36 - near.y, 0.02, 0.98)), 1.2);
	col = mix(col, bough.rgb * 0.9, bough.a);
	// The mist takes the green out of it, and the whole of it is brighter than anything in the room.
	ALBEDO = mix(vec3(dot(col, vec3(0.3, 0.59, 0.11))), col, 0.92) * energy * vec3(1.0, 1.0, 0.97) + vec3(0.045);
	ALBEDO *= sky_left * mix(0.45, 1.0, step(0.9, sky_left.g));      // at two in the morning the leaves are only a darker dark
}
