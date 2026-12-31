shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled;
// What is over the broken skylight: a white overcast, and the crowns of the
// trees that have closed round the roof. Drawn on a sheet just above the hole
// but looked up along the ray to where it would really be, so it slides behind
// the glazing bars as you walk.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
#include "res://src/shaders/wood_row.gdshaderinc"
uniform sampler2D trees : repeat_disable, filter_linear_mipmap;      // the wood's own pictures, set by src/world/yard_sky.gd
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.84, 0.92, 0.88);
uniform vec3 leaf : source_color = vec3(0.16, 0.24, 0.08);
uniform float energy = 1.7;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 ray = normalize(wpos - CAMERA_POSITION_WORLD);
	vec2 at = wpos.xz + ray.xz / max(ray.y, 0.12) * 5.0;
	vec2 sway = vec2(sin(TIME * 0.5 + at.y * 0.4), cos(TIME * 0.41 + at.x * 0.5)) * 0.012;
	float boughs = texture(noise_tex, at * 0.052 + sway * 0.4).r;
	float twigs = texture(noise_tex, at * 0.21 + sway).r;
	float leaves = texture(noise_tex, at * 0.83 - sway * 2.0).r;
	// Open in the middle, closing in from every side.
	float crowd = smoothstep(1.0, 7.5, length(at - vec2(4.3, 11.0)));
	float open_sky = smoothstep(0.44, 0.56, boughs * 0.45 + twigs * 0.33 + leaves * 0.22 + 0.13 - crowd * 0.2);
	// Leaves with the sky behind them glow a little.
	ALBEDO = mix(leaf * (0.35 + 1.1 * leaves), color * energy, open_sky) * sky_left * mix(0.30, 1.0, as_day);
	if (real_sky > 0.5) {
		// Two rings of trees round the roof, bare as those in the yard, and the sky over their tops.
		vec3 seen = sky_seen(ray) + sky_disc(ray);
		vec3 lit = sky_card(vec3(-ray.x, -0.2, -ray.z)) * 0.35 + beam_light * 0.03 * (1.0 - dot(ray, beam_dir));
		vec3 back = wpos - vec3(4.5, 0.0, 11.25);
		for (int k = 0; k < 2; k++) {
			float far = k == 0 ? 11.0 : 6.0;
			// Out to a wall standing `far` metres round the middle of the hole.
			float a = max(dot(ray.xz, ray.xz), 1e-5);
			float b = dot(back.xz, ray.xz);
			vec3 p = back + ray * ((sqrt(max(b * b - a * (dot(back.xz, back.xz) - far * far), 0.0)) - b) / a);
			float places = k == 0 ? 21.0 : 11.0;
			float gap = 6.2831853 * far / places;
			vec2 tree = wood_row(trees, vec2((atan(p.x, p.z) + 3.1415927) * far, p.y + 0.2), length(fwidth(p)) * 0.6, gap, 14.5, float(k) * 3.0, places);
			seen = mix(seen, vec3(0.075, 0.066, 0.046) * (0.5 + tree.y) * lit, tree.x);
		}
		ALBEDO = seen;
	}
}
