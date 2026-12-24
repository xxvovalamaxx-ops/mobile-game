shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled;
// What is over the broken skylight: a white overcast, and the crowns of the
// trees that have closed round the roof. Drawn on a sheet just above the hole
// but looked up along the ray to where it would really be, so it slides behind
// the glazing bars as you walk.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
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
		// From below, leaves are dark unless the sun stands behind them.
		float towards = max(dot(ray, beam_dir), 0.0);
		vec3 crown = leaf * (0.35 + 1.1 * leaves) * (sky_card(vec3(0.0, 1.0, 0.0)) * 0.30 + beam_light * (0.03 + 0.45 * pow(towards, 6.0)));
		ALBEDO = mix(crown, sky_seen(ray) + sky_disc(ray), open_sky);
	}
}
