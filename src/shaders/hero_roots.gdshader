shader_type spatial;
// The roots at the feet of the corridor's pillars (tools/models/roots.py): old wood
// whose bark has split and in places gone, moss on its back, mud where it lies.
// UV is metres of bark. Vertex colour: r = chance, g = moss, b = height above the
// ground over 4 cm, a = how open to the air.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D bark_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;      // a = how deep in a split
uniform sampler2D bark_nor : repeat_enable, filter_linear_mipmap_anisotropic;      // rg = slope, b = roughness
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D map_tex : hint_default_black, repeat_disable, filter_linear;      // r = water level, as in hero_floor.gdshader
uniform vec4 map_rect = vec4(0.0, 4.6, 16.0, 3.4);
uniform vec3 tint = vec3(0.56, 0.53, 0.50);      // damp wood in a dead building, not driftwood

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(NORMAL);
	float up = dot(n, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec2 uv = UV * vec2(5.0, 2.5);
	vec4 bark = texture(bark_diff, uv);
	vec3 skin = texture(bark_nor, uv).rgb;
	float patchy = texture(noise_tex, wpos.xz * 1.7 + wpos.y).r;
	float fine = texture(noise_tex, wpos.xz * 9.0 + wpos.y * 5.0).r;
	// No two roots the same age, and none the same colour all along.
	vec3 col = bark.rgb * tint * mix(vec3(0.62, 0.58, 0.53), vec3(1.02, 0.98, 0.90), clamp(vcol.r * 0.5 + patchy * 0.75 - 0.05, 0.0, 1.0));
	// Mud has crept up from the ground, furthest along the splits.
	float mud = 1.0 - smoothstep(0.04, 0.42, vcol.b + (fine - 0.5) * 0.45 + (patchy - 0.5) * 0.25 - bark.a * 0.12);
	col = mix(col, mix(vec3(0.030, 0.021, 0.013), vec3(0.075, 0.054, 0.034), fine), mud * 0.88);
	// Moss sits on its back, in the lee, by the wall.
	vec2 cushion = UV * 5.3;
	vec3 green = texture(moss_albedo, cushion).rgb;
	float moss = smoothstep(0.40, 0.60, vcol.g + (fine - 0.5) * 0.40 + (patchy - 0.5) * 0.34 + (green.g - 0.22) * 0.9 + up * 0.06 + bark.a * 0.12);
	col = mix(col, green * mix(vec3(0.20, 0.20, 0.09), vec3(0.56, 0.55, 0.27), smoothstep(0.08, 0.45, green.g)) * mix(0.5, 1.05, fine), moss * 0.92);
	// Below the water it goes brown and dim; a hand above it the wood has drunk itself dark.
	float over = wpos.y - (texture(map_tex, (wpos.xz - map_rect.xy) / map_rect.zw).r * 0.04 - 0.032);
	float sunk = 1.0 - smoothstep(-0.0004, 0.0004, over);
	float soaked = 1.0 - smoothstep(0.002, 0.016, over + (fine - 0.5) * 0.012);
	col *= mix(1.0, 0.48, soaked);
	col = mix(col, col * 0.4 * exp(min(over, 0.0) * vec3(110.0, 140.0, 190.0)) + vec3(0.012, 0.009, 0.0055), sunk);
	vec3 m = mix(normal_from_rg(skin.rg, mix(0.85, 0.3, max(moss, mud * 0.8))), normal_from_rg(texture(moss_normal, cushion).rg, 1.6), moss * 0.75);
	n = normalize(TANGENT * m.x + BINORMAL * m.y + n * m.z);
	n = normalize(mix(n, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, sunk * 0.95));
	NORMAL = n;
	float open = vcol.a * vcol.a * (1.0 - 0.45 * bark.a);
	ALBEDO = col * mix(0.42, 1.0, smoothstep(0.05, 0.75, vcol.a));
	AO = open;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = mix(mix(skin.b, 0.96, moss), mix(0.38, 0.62, fine), mud * 0.85);
	ROUGHNESS = mix(mix(ROUGHNESS, 0.40, soaked * 0.8), 0.07, sunk);
	SPECULAR = mix(0.30, 0.45, max(mud, soaked));
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
