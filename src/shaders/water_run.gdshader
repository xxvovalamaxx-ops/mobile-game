shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;
// Water finding its way down a wall: a dark stain with two thin runs in it.
// One quad a few millimetres off the plaster, UV.y = 0 at the top.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec2 span = vec2(0.6, 2.7);  // metres
uniform float seed = 0.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float x = (UV.x - 0.5) * span.x;
	float y = UV.y * span.y;
	// Where the runs go does not change; the plaster decided that long ago.
	float bend = texture(noise_tex, vec2(seed, y * 0.2)).r;
	float bend2 = texture(noise_tex, vec2(seed + 0.37, y * 0.33)).r;
	float a = x - (bend - 0.5) * 0.34;
	float c = a - smoothstep(0.7, 1.5, y) * 0.09 - max(y - 1.4, 0.0) * 0.05 - (bend2 - 0.5) * 0.3 * smoothstep(0.7, 1.2, y);
	// Fatter waves of it slide down over the rest.
	float surge = texture(noise_tex, vec2(x * 1.5 + seed, y * 0.35 - TIME * 0.42)).r;
	float skin = texture(noise_tex, vec2(x * 6.0, y * 1.6 - TIME * 0.9)).r;
	float wide_a = 0.009 + 0.016 * smoothstep(0.42, 0.66, surge);
	float wide_c = (0.006 + 0.011 * smoothstep(0.4, 0.6, 1.0 - surge)) * smoothstep(0.7, 0.95, y);
	float run_a = smoothstep(wide_a, wide_a * 0.55, abs(a));
	float run_c = smoothstep(wide_c, wide_c * 0.5, abs(c)) * step(0.7, y);
	float run = max(run_a, run_c) * mix(0.45, 1.0, smoothstep(0.36, 0.56, surge * 0.5 + skin * 0.5));
	float across = run_a >= run_c ? a / wide_a : c / max(wide_c, 0.001);
	float reach = 0.075 + 0.07 * smoothstep(0.0, span.y, y) + (bend2 - 0.5) * 0.08 + (skin - 0.5) * 0.03;
	float stain = smoothstep(reach, reach * 0.35, min(abs(a), abs(c)));

	vec3 side = normalize(TANGENT);
	vec3 along = normalize(BINORMAL);
	NORMAL = normalize(NORMAL + side * clamp(across, -1.0, 1.0) * 0.85 * run + along * (skin - 0.5) * (0.5 + run * 1.6));
	ALBEDO = mix(vec3(0.018, 0.02, 0.014), vec3(0.05, 0.058, 0.05), run);
	ALPHA = max(stain * 0.72, run * 0.8) * smoothstep(0.0, 0.12, y);
	ROUGHNESS = mix(0.42, 0.1, run);
	// It catches the light in broken glints, never as one line.
	SPECULAR = mix(0.4, 0.9, run * smoothstep(0.36, 0.56, skin));
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
