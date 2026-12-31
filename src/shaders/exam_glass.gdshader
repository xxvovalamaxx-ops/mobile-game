shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_back;
// Window glass nobody has washed for fifty years: a film that thickens downwards, runs
// through it, bright green-white broken edges. What it reflects stays as bright as on
// clean glass (hence the premultiplied blending). UV in metres; vertex colour g dirt, a 1 on an edge.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n1 = texture(noise_tex, UV * 2.1).r;
	float n2 = texture(noise_tex, UV * 13.0).r;
	float run = texture(noise_tex, vec2(UV.x * 9.0, UV.y * 0.45)).r * 0.7 + texture(noise_tex, vec2(UV.x * 31.0, UV.y * 1.7)).r * 0.3;
	float film = smoothstep(0.22, 0.78, n1 * 0.62 + n2 * 0.14 + run * 0.35 - 0.05);
	film = clamp(film * (0.35 + 0.8 * COLOR.g) - 0.45 * smoothstep(0.55, 0.68, run), 0.05, 0.85);
	float edge = COLOR.a;
	float a = mix(film, 0.8, edge);
	vec3 n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	ALBEDO = mix(vec3(0.2, 0.185, 0.145), vec3(0.3, 0.4, 0.34), edge) * a;
	ALPHA = a;
	ROUGHNESS = mix(0.06, 0.55, film);
	SPECULAR = 0.5;
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4((vec3(n1, n2, run) - 0.5) * 0.02, 0.0)).xyz);
	IRRADIANCE = air_light_at(wpos, n);
}
