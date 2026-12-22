shader_type spatial;
// The banks along the corridor's walls: fifty autumns of leaves gone to mould.
// Vertex colour: r = how deep the bank is here, g = chance.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D soil_albedo : source_color, repeat_enable, filter_linear_mipmap;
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
	vec3 n = normalize(wnrm);
	vec2 p = wpos.xz;
	float n_fine = texture(noise_tex, p * 0.83 + vec2(0.3, 0.6)).r;
	vec3 mould = (texture(soil_albedo, p * 0.62).rgb * 0.85 + 0.012) * mix(0.7, 1.35, n_fine);
	vec2 q = vec2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) * 0.9;
	vec3 scan = texture(litter_albedo, q).rgb;
	float lum = dot(scan, vec3(0.3, 0.59, 0.11));
	// What has rotted is nearly one colour, and dark between the pieces.
	vec3 rot = mix(scan, vec3(lum) * vec3(1.35, 0.98, 0.62), 0.6) * vec3(0.42, 0.38, 0.33) * smoothstep(0.02, 0.3, lum);
	float litter = smoothstep(0.02, 0.22, COLOR.r + (lum - 0.2) * 0.5 + (n_fine - 0.5) * 0.3);
	vec3 col = mix(mould, rot, litter * 0.85);
	float moss = smoothstep(0.62, 0.8, COLOR.g + (n_fine - 0.5) * 0.7);
	col = mix(col, texture(moss_albedo, p * 2.1).rgb * vec3(0.38, 0.43, 0.24), moss * 0.55);
	vec3 m = normal_from_rg(texture(litter_normal, q).rg, 1.3);
	vec2 turn = vec2(m.x * 0.8 - m.y * 0.6, -(m.x * 0.6) - m.y * 0.8);
	vec3 bumped = normalize(n + vec3(turn.x, 0.0, turn.y));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
	AO = 0.45 + 0.55 * smoothstep(0.02, 0.25, lum);
	AO_LIGHT_AFFECT = 0.4;
	IRRADIANCE = air_light_at(wpos, bumped);
}
