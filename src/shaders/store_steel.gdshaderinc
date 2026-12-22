// Steel fifty years on, for the storeroom (tools/models/store_tex.py paints the maps,
// store_kit.py the vertex colours). A coat of paint, or bare tinplate, lies over rust;
// the map says in which order it lets go and the mesh how far it has got, so the broken
// edge of the paint stays sharp however near you come. UV is in metres.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D rust_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D steel_data : hint_default_white, repeat_enable, filter_linear_mipmap;   // r who goes first, g roughness, b scuffs
uniform vec3 coat : source_color = vec3(0.36, 0.38, 0.38);      // the paint
uniform float coat_rough = 0.52;
uniform float coat_metal = 0.0;
uniform float rusted = 0.0;           // more or less rust than the mesh says
uniform float tile = 0.5;             // metres the maps cover
uniform float rust_relief = 0.85;     // how coarse the scale stands
uniform float settle = 0.75;          // dust on what lies flat
uniform vec3 dust_color : source_color = vec3(0.47, 0.43, 0.37);

void old_steel(vec2 uv_m, vec4 paint, vec3 world_up_n, out vec3 albedo, out vec3 bump, out float rough, out float metal) {
	vec2 uv = uv_m / tile;
	vec3 data = texture(steel_data, uv).rgb;
	float gone = clamp(paint.g + rusted, 0.0, 1.0) * 1.12 - 0.06;
	float hold = smoothstep(gone - 0.012, gone + 0.02, data.r);
	// The step down from paint to rust, felt from its slope.
	float e = 1.0 / 1024.0;
	vec2 slope = vec2(texture(steel_data, uv + vec2(e, 0.0)).r, texture(steel_data, uv + vec2(0.0, e)).r) - data.r;
	float lip = smoothstep(gone - 0.05, gone, data.r) * (1.0 - smoothstep(gone + 0.01, gone + 0.06, data.r));
	vec2 rust_n = texture(rust_normal, uv).rg * 2.0 - 1.0;
	vec3 rust = texture(rust_tex, uv).rgb;
	rust = mix(rust, vec3(dot(rust, vec3(0.36, 0.5, 0.14))), 0.13) * 0.95;      // old rust is browner than it is red
	// Rust weeps into the paint round every hole in it.
	float weep = 1.0 - smoothstep(gone, gone + 0.4, data.r);
	vec3 skin = coat * (0.42 + 1.05 * data.b);
	skin = mix(skin, vec3(0.115, 0.052, 0.024) * (0.6 + data.b), weep * sqrt(weep) * 0.9);
	albedo = mix(rust, skin, hold);
	bump = vec3(mix(rust_n * rust_relief, rust_n * 0.16, hold) + vec2(-slope.x, slope.y) * lip * 9.0, 1.0);
	bump = normalize(bump);
	rough = mix(data.g, coat_rough + (data.b - 0.5) * 0.3 + weep * 0.2, hold);
	metal = coat_metal * hold * (1.0 - weep);
	float flat_up = smoothstep(0.55, 0.95, world_up_n.y) * settle * paint.b;
	float dust = flat_up * smoothstep(0.75, 0.2, data.r * 0.6 + rust_n.x * 0.35 + data.b * 0.25 - (1.0 - paint.r) * 0.25);
	albedo = mix(albedo, dust_color * (0.55 + 0.6 * data.b), dust * 0.72);
	rough = mix(rough, 0.97, dust);
	metal *= 1.0 - dust;
	bump = normalize(mix(bump, vec3(0.0, 0.0, 1.0), dust * 0.5));
}
