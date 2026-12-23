shader_type spatial;
render_mode blend_mix, depth_draw_never;
// What iron does to the wood it is screwed to: a dark line of contact, a brown
// halo where the wet stood behind it, and streaks where it ran. A card behind
// the iron, a hair in front of the paint. Lit
// like everything else. (Not a multiplying glaze: the phone renderer halves what it
// writes, so white would come out grey.)
//
// UV: millimetres from the middle of the iron; UV2: half its width and height.
// Vertex colour: r strength of the rust, g of the shadow, b how far it ran (of 100 mm), a which noise.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 seed = COLOR.a * vec2(5.3, 9.1);
	float broad = texture(noise_tex, UV * 0.006 + seed).r - 0.5;
	float fine = texture(noise_tex, UV * 0.035 + seed).r - 0.5;
	vec2 out_by = abs(UV) - UV2;
	float away = length(max(out_by, 0.0)) + min(max(out_by.x, out_by.y), 0.0);
	float shadow = exp(-max(away, 0.0) * 0.42) * COLOR.g;
	float halo = smoothstep(9.0, 0.0, away + broad * 16.0 + fine * 9.0);
	// Streaks: narrow, each its own length, fading as they go.
	float below = -UV.y - UV2.y;
	float lane = texture(noise_tex, vec2(UV.x * 0.021 + UV.y * 0.0006, UV.y * 0.0011) + seed).r;
	float hair = texture(noise_tex, vec2(UV.x * 0.085, UV.y * 0.0045) + seed).r;
	float reach = COLOR.b * 100.0 * smoothstep(0.34, 0.66, lane);
	float runs = step(0.0, below + 6.0) * smoothstep(reach, reach * 0.15, below) * smoothstep(2.0, -5.0, out_by.x + fine * 6.0) * (0.35 + 0.9 * hair);
	float wet = clamp(halo * COLOR.r, 0.0, 1.0) * 0.82;
	float ran = clamp(runs * COLOR.r, 0.0, 1.0) * 0.86;
	float dark = clamp(shadow, 0.0, 1.0) * 0.88;
	// Old stain is brown; only the last water down a streak is orange. The line of contact lies over both.
	vec3 fresh = mix(vec3(0.058, 0.034, 0.021), vec3(0.135, 0.058, 0.026), smoothstep(0.52, 0.80, hair));
	vec3 col = mix(vec3(0.036, 0.0225, 0.015), fresh, ran / max(wet + ran, 0.001));
	float under = 1.0 - (1.0 - wet) * (1.0 - ran);
	ALPHA = 1.0 - (1.0 - under) * (1.0 - dark);
	ALBEDO = (col * under * (1.0 - dark) + vec3(0.005, 0.004, 0.0035) * dark) / max(ALPHA, 0.001);
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
