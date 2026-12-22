shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;
// Soil washed against the roots and caught in their forks. It lies over the tiles in
// a skin that thins to nothing, clod by clod. Vertex colour: r = chance, g = moss,
// b = how much of it there is, a = how open to the air.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D soil_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D soil_normal : hint_normal, repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wnrm);
	vec2 s = vec2(wpos.x * 0.88 - wpos.z * 0.47, wpos.x * 0.47 + wpos.z * 0.88) * 2.1;
	vec3 soil = texture(soil_albedo, s).rgb;
	float lum = dot(soil, vec3(0.3, 0.59, 0.11));
	float fine = texture(noise_tex, wpos.xz * 5.0).r;
	vec3 col = (mix(soil, vec3(lum) * vec3(1.35, 1.0, 0.68), 0.6) * 0.85 + vec3(0.012, 0.009, 0.006)) * mix(0.6, 1.25, fine);
	vec3 m = normal_from_rg(texture(soil_normal, s).rg, 1.9);
	vec3 bumped = normalize(n + vec3(m.x * 0.88 - m.y * 0.47, 0.0, -m.x * 0.47 - m.y * 0.88));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col * mix(0.35, 1.0, vcol.a);
	// It never quite dries down here.
	ROUGHNESS = mix(0.36, 0.78, fine);
	SPECULAR = 0.45;
	AO = vcol.a * vcol.a;
	AO_LIGHT_AFFECT = 0.45;
	ALPHA = smoothstep(0.10, 0.42, vcol.b + (lum - 0.16) * 0.9 + (fine - 0.5) * 0.45);
	IRRADIANCE = air_light_at(wpos, bumped);
}
