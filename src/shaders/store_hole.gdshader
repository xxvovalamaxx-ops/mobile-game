shader_type spatial;
render_mode unshaded, fog_disabled;
// The hole in the slab over the storeroom. The slab itself is a flat face you cannot cut, so
// this patch looks up through itself: broken concrete round the edge, floor joists across it,
// torn boards above them and grey daylight beyond, each at its own height.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec2 middle = vec2(13.75, 1.05);
uniform vec2 half_size = vec2(0.41, 0.31);
uniform vec3 day : source_color = vec3(0.72, 0.77, 0.78);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Above 0 inside the opening at this height; ragged, and never the same twice.
float open_at(vec2 p, float grow, float shift) {
	vec2 q = (p - middle) / half_size;
	float n = texture(noise_tex, p * 0.9 + shift).r * 0.7 + texture(noise_tex, p * 3.7 + shift).r * 0.3;
	return grow - length(q) + (n - 0.5) * 1.1;
}

void fragment() {
	vec3 eye = normalize(wpos - CAMERA_POSITION_WORLD);
	vec2 slide = eye.xz / max(eye.y, 0.12);
	vec2 slab = wpos.xz + slide * 0.16;          // the top of the concrete
	vec2 joist = wpos.xz + slide * 0.24;
	vec2 deck = wpos.xz + slide * 0.36;          // what is left of the floor above
	vec2 far = wpos.xz + slide * 2.6;            // the ceiling and the window of the room up there
	// Under the real sky: only what the room upstairs hands down through the hole.
	vec3 dim = real_sky > 0.5 ? sky_card(vec3(0.0, 1.0, 0.0)) * 0.05 : sky_left;
	float grit = texture(noise_tex, wpos.xz * 9.0).r;
	float sky = smoothstep(0.28, 0.72, texture(noise_tex, far * 0.16 + 0.2).r + (far.y - middle.y) * -0.1);
	vec3 col = day * mix(0.55, 1.5, sky) * sky_left * mix(0.30, 1.0, as_day);
	if (real_sky > 0.5) {
		col = day * mix(0.04, 0.45, sky) * sky_card(vec3(0.0, 1.0, 0.0));
	}
		float rot = open_at(deck + vec2(0.0, floor(deck.x / 0.14) * 0.37), 1.02, floor(deck.x / 0.14) * 0.31);
	col = mix(vec3(0.03, 0.026, 0.021) * (0.6 + grit) * dim, col, smoothstep(-0.02, 0.05, rot));
	float beam = abs(fract((joist.y + 0.2) / 0.46) - 0.5) * 0.46;
	col = mix(col, vec3(0.045, 0.037, 0.028) * (0.5 + grit) * dim, smoothstep(0.032, 0.028, beam));
	float wall = smoothstep(0.03, -0.02, open_at(slab, 1.12, 0.0));
	col = mix(col, vec3(0.16, 0.155, 0.14) * (0.35 + 0.9 * grit) * dim, wall);
	ALBEDO = col;
}
