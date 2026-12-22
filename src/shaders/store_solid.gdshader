shader_type spatial;
// Crumbs, plaster, brick, wadding: a scan's grain over a colour the mesh picks from a
// ramp of three (vertex green). UV is in metres.
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D grain_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D grain_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform float tile = 0.4;
uniform float grain_mean = 0.3;       // average brightness of the scan, taken out of it
uniform float relief = 1.0;
uniform vec3 low : source_color = vec3(0.3, 0.27, 0.23);
uniform vec3 mid : source_color = vec3(0.55, 0.51, 0.45);
uniform vec3 high : source_color = vec3(0.7, 0.67, 0.6);
uniform sampler2D soil_tex : repeat_enable, filter_linear_mipmap;
uniform float soil = 0.0;               // damp and mud, for what lies on the floor
uniform float rough = 0.94;
uniform vec3 dust_color : source_color = vec3(0.47, 0.43, 0.37);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = UV / tile;
	vec3 g = texture(grain_tex, uv).rgb;
	vec3 n = vec3((texture(grain_normal, uv).rg * 2.0 - 1.0) * relief, 1.0);
	float up = smoothstep(0.4, 0.95, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	vec3 tone = COLOR.g < 0.5 ? mix(low, mid, COLOR.g * 2.0) : mix(mid, high, COLOR.g * 2.0 - 1.0);
	ALBEDO = tone * mix(vec3(1.0), g / grain_mean, 0.75);
	if (soil > 0.0) {
		vec2 at = UV;           // the picture folds over the broken sides, so the mud does too
		float mud = texture(soil_tex, at * 0.9).r * 0.5 + texture(soil_tex, at.yx * 4.3 + 0.3).r * 0.5;
		float pit = texture(soil_tex, at * 14.0).r;
		ALBEDO *= mix(vec3(1.0), vec3(0.34, 0.31, 0.26), smoothstep(0.4, 0.66, mud) * soil);
		ALBEDO *= mix(1.0, 0.55, smoothstep(0.55, 0.72, pit) * soil);
	}
	ALBEDO = mix(ALBEDO, dust_color * 0.8, up * COLOR.b * 0.4) * mix(0.4, 1.0, smoothstep(0.1, 0.85, COLOR.r));
	NORMAL = normalize(TANGENT * n.x + BINORMAL * n.y + NORMAL * n.z);
	ROUGHNESS = rough;
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.5;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(vec3(wpos.x, min(wpos.y, 2.25), wpos.z), (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
