shader_type spatial;
// The banks along the corridor's walls: fifty autumns of leaves gone to mould.
// Vertex colour: r = how deep the bank is here, g = chance, b = the heart of a mound of roots: bare mud and moss.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D soil_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D soil_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D litter_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D litter_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wnrm);
	vec2 p = wpos.xz;
	float n_fine = texture(noise_tex, p * 0.83 + vec2(0.3, 0.6)).r;
	vec2 s = vec2(p.x * 0.88 - p.y * 0.47, p.x * 0.47 + p.y * 0.88) * 1.45;
	vec3 soil = texture(soil_albedo, s).rgb;
	float dusk = dot(soil, vec3(0.3, 0.59, 0.11));
	vec3 mould = (mix(soil, vec3(dusk) * vec3(1.35, 1.0, 0.68), 0.65) * 1.1 + vec3(0.016, 0.012, 0.008)) * mix(0.7, 1.4, n_fine);
	vec3 lumps = normal_from_rg(texture(soil_normal, s).rg, 1.9);
	vec2 q = vec2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) * 0.9;
	vec3 scan = texture(litter_albedo, q).rgb;
	float lum = dot(scan, vec3(0.3, 0.59, 0.11));
	// What has rotted is nearly one colour, and dark between the pieces.
	vec3 rot = mix(scan, vec3(lum) * vec3(1.35, 0.98, 0.62), 0.6) * vec3(0.36, 0.31, 0.25) * smoothstep(0.02, 0.3, lum) * (1.0 - 0.45 * smoothstep(0.25, 0.6, lum));
	float litter = smoothstep(0.02, 0.22, vcol.r + (lum - 0.2) * 0.5 + (n_fine - 0.5) * 0.3) * (1.0 - smoothstep(0.05, 0.5, vcol.b + (n_fine - 0.5) * 0.4));
	vec3 col = mix(mould, rot, litter * 0.85);
	float moss = smoothstep(0.56, 0.74, vcol.g * 0.55 + vcol.b * 0.42 + (n_fine - 0.5) * 0.9 + n.y * 0.05);
	vec3 green = texture(moss_albedo, p * 3.1).rgb;
	col = mix(col, green * mix(vec3(0.34, 0.38, 0.17), vec3(0.62, 0.66, 0.30), smoothstep(0.1, 0.5, green.g)), moss * 0.9);
	vec3 m = normal_from_rg(texture(litter_normal, q).rg, 1.3);
	vec2 turn = vec2(m.x * 0.8 - m.y * 0.6, -(m.x * 0.6) - m.y * 0.8);
	vec2 clod = vec2(lumps.x * 0.88 - lumps.y * 0.47, -lumps.x * 0.47 - lumps.y * 0.88);
	turn = mix(clod, turn, litter);
	vec3 bumped = normalize(n + vec3(turn.x, 0.0, turn.y));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	// Mud never quite dries down here.
	ROUGHNESS = mix(mix(0.42, 0.75, n_fine), 0.92, max(litter, moss));
	SPECULAR = mix(0.45, 0.25, litter);
	AO = 0.45 + 0.55 * smoothstep(0.02, 0.25, lum);
	AO_LIGHT_AFFECT = 0.4;
	IRRADIANCE = air_light_at(wpos, bumped);
}
