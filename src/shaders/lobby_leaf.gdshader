shader_type spatial;
render_mode cull_disabled, skip_vertex_transform;
// Birch leaves, all in one mesh (tools/models/lobby_birch.py). Vertex colour:
// r how far this corner swings, g phase of its bough, b tone, a how much light.
// Light through the blade is worked out in light(): the engine's BACKLIGHT turns
// leaves black under spotlights in the mobile renderer.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D leaf_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float sway = 0.02;

varying vec4 daylight;
varying float tone;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	float ph = COLOR.g * TAU;
	float gust = 0.55 + 0.45 * sin(TIME * 0.21 + ph * 0.3);
	wp += vec3(sin(TIME * 0.9 + ph), 0.3 * sin(TIME * 1.3 + ph * 2.0), cos(TIME * 0.71 + ph * 1.7)) * COLOR.r * sway * gust;
	wp += wn * sin(TIME * 5.1 + ph * 9.0 + wp.x * 31.0) * COLOR.r * sway * 0.22 * gust;      // birch leaves tremble
	daylight = mix(air_light_at(wp, wn), air_light_at(wp, -wn), 0.42);
	tone = COLOR.b;
	VERTEX = (VIEW_MATRIX * vec4(wp, 1.0)).xyz;
	NORMAL = normalize(mat3(VIEW_MATRIX) * wn);
}

void fragment() {
	vec4 leaf = texture(leaf_tex, UV);
	if (leaf.a < 0.45) {
		discard;
	}
	vec3 col = leaf.rgb * (0.72 + 0.6 * tone);
	ALBEDO = FRONT_FACING ? col : mix(col, vec3(dot(col, vec3(0.33))) * vec3(1.15, 1.2, 0.9), 0.35);
	ROUGHNESS = 0.58;
	SPECULAR = 0.28;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	IRRADIANCE = daylight * 0.72;      // they shade each other, and nothing else here knows it
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (max(nl, 0.0) + max(-nl, 0.0) * vec3(0.42, 0.50, 0.16)) / PI;
	if (nl > 0.0) {
		float nh = max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0);
		SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * pow(nh, 22.0) * 0.05 * nl;
	}
}
