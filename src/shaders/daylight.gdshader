shader_type spatial;
render_mode unshaded, shadows_disabled;
// What shows between the boards of a covered window: an overcast sky behind
// branches that never quite keep still.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.8, 0.93, 0.86);
uniform float energy = 2.4;
instance uniform float seed = 0.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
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
		vec3 bough = vec3(0.035, 0.032, 0.022) * sky_card(vec3(-d.x, 0.3, -d.z));
		ALBEDO = mix(bough, seen_outside(d, (boughs - 0.5) * 0.7), open_sky);
	}
}
