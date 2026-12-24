shader_type spatial;
render_mode unshaded, shadows_disabled;
// What shows between the boards of a covered window: an overcast sky behind
// branches that never quite keep still.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
#include "res://src/shaders/wood_row.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.8, 0.93, 0.86);
uniform float energy = 2.4;
instance uniform float seed = 0.0;
uniform sampler2D trees : repeat_disable, filter_linear_mipmap;      // the wood's own pictures, set by src/world/yard_sky.gd

varying vec3 wpos;
varying vec3 way_out;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	way_out = -normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// A row of trees standing `away` metres before the wall, as somebody looking along `d` sees it.
vec2 row(vec3 d, float away, float gap, float tall, float own) {
	vec3 p = wpos + d * (away / max(dot(d, way_out), 0.04));
	return wood_row(trees, vec2(dot(p, vec3(way_out.z, 0.0, -way_out.x)), p.y + 0.2), max(length(dFdx(p)), length(dFdy(p))), gap, tall, own, 0.0);
}

// Out there: the sky, sun or moon, the mist at its foot, two rows of the wood, the ground.
vec3 from_window(vec3 d) {
	vec3 up = normalize(vec3(d.x, max(d.y, 0.02), d.z));
	float top = mix(0.10, 0.34, clamp(yard_air.x * 0.7, 0.0, 1.0));
	vec3 mist = mist_shine(d);
	vec3 col = mix(sky_seen(up), mist, smoothstep(top, top * 0.12, d.y) * 0.9) + sky_disc(d);
	float down = (wpos.y + 0.2) / max(-d.y, 1e-4);
	col = mix(col, mix(yard_below(), mist, mist_takes(down, 0.0)), smoothstep(0.0, -0.01, d.y));
	// We see them from the house, from their dark side.
	vec3 lit = sky_card(vec3(-d.x, 0.2, -d.z)) * 0.30 + beam_light * 0.03 * (1.0 - dot(d, beam_dir));
	vec2 far = row(d, 16.0, 2.6, 15.0, 0.37);
	col = mix(col, mix(vec3(0.075, 0.068, 0.050) * (0.5 + far.y) * lit, mist, mist_takes(16.0, wpos.y + 16.0 * d.y)), far.x);
	vec2 near = row(d, 5.0, 3.3, 10.5, 0.81);
	return mix(col, vec3(0.065, 0.058, 0.042) * (0.5 + near.y) * lit, near.x);
}

void fragment() {
	vec2 uv = UV + vec2(seed * 0.37, seed * 0.11);
	float sway = sin(TIME * 0.55 + seed * 9.0) * 0.014;
	float boughs = texture(noise_tex, uv * vec2(1.3, 1.0) + vec2(sway, TIME * 0.003)).r;
	float twigs = texture(noise_tex, uv * vec2(4.6, 3.4) + vec2(-sway * 2.0, sway)).r;
	float open_sky = smoothstep(0.4, 0.6, boughs * 0.62 + twigs * 0.38);
	float height = mix(1.0, 0.62, UV.y);
	ALBEDO = color * energy * mix(0.06, 1.0, open_sky) * height * sky_left * mix(0.16, 1.0, as_day);      // a gap in the boards is a shade less black than the boards, no more
	if (real_sky > 0.5) {
		vec3 d = normalize(wpos - CAMERA_POSITION_WORLD);
		if (abs(way_out.y) < 0.5) {
			ALBEDO = from_window(d);
		} else {
			vec3 bough = vec3(0.035, 0.032, 0.022) * sky_card(vec3(-d.x, 0.3, -d.z));
			ALBEDO = mix(bough, seen_outside(d, (boughs - 0.5) * 0.7), open_sky);
		}
	}
}
