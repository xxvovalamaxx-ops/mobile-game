shader_type spatial;
render_mode cull_disabled;
// The lobby's birch: white bark with its pores, the split black foot, brown twigs
// and roots, and curls of loose bark that are tan on the inside. UV is in repeats
// of the scan. Vertex colour: r 0 white .. 1 brown, g how black, b 1 on a curl.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D white_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D white_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D brown_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D brown_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	float broad = texture(noise_tex, UV * vec2(0.35, 0.21)).r;
	float fine = texture(noise_tex, UV * vec2(2.3, 1.7) + 0.3).r;
	vec3 white = texture(white_tex, UV).rgb;
	vec3 brown = texture(brown_tex, UV * vec2(0.8, 0.5)).rgb;
	float dark = smoothstep(0.30, 0.62, COLOR.g + (fine - 0.5) * 0.55);
	// Paper bark after fifteen damp years indoors: grey more than white, green on the shaded side.
	vec3 col = white * mix(vec3(0.62, 0.60, 0.54), vec3(0.78, 0.76, 0.70), broad);
	col = mix(col, col * vec3(0.66, 0.68, 0.46), smoothstep(0.45, 0.75, broad * 0.6 + fine * 0.4 - wnrm.x * 0.12) * 0.7);
	col = mix(col, brown * vec3(0.34, 0.31, 0.29) * (0.6 + 0.8 * fine), dark);
	// Young wood is dark: red-brown and shining, crossed by pale pores, greyed with dust and algae.
	float pore = smoothstep(0.62, 0.72, texture(noise_tex, UV * vec2(0.9, 7.0) + 0.11).r);
	vec3 young = mix(brown * vec3(0.36, 0.29, 0.25), vec3(0.045, 0.047, 0.034), 0.25 + 0.5 * smoothstep(0.4, 0.7, broad)) * (0.55 + 0.9 * fine) + 0.035 * pore;
	young = mix(young, young * vec3(0.62, 0.54, 0.46), smoothstep(0.1, 0.45, COLOR.g));      // roots are wet earth's colour
	col = mix(col, young, COLOR.r);
	vec2 rg = mix(texture(white_normal, UV).rg, texture(brown_normal, UV * vec2(0.8, 0.5)).rg, max(dark, COLOR.r));
	float inner = COLOR.b * float(!FRONT_FACING);
	col = mix(col, vec3(0.200, 0.125, 0.070) * (0.7 + 0.6 * fine), inner);
	// Moss from the ground up, on whatever faces the sky.
	float low = smoothstep(0.75, 0.0, wpos.y);
	float tuft = dot(texture(moss_albedo, UV * 2.3).rgb, vec3(0.33));
	float moss = smoothstep(0.50, 0.72, low * 0.42 + max(wnrm.y, 0.0) * 0.30 * step(wpos.y, 1.2) + (broad - 0.5) * 0.7 + tuft * 0.6 + 0.12) * (1.0 - COLOR.b);
	col = mix(col, mix(vec3(0.022, 0.025, 0.011), vec3(0.050, 0.056, 0.022), smoothstep(0.05, 0.4, tuft)), moss * 0.9);
	vec3 m = normal_from_rg(rg, mix(1.2, 1.9, dark) * (1.0 - 0.6 * inner));
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(TANGENT * m.x + BINORMAL * m.y + n * m.z);
	ALBEDO = col;
	ROUGHNESS = mix(0.72 + 0.2 * (fine - 0.5), 0.95, max(max(moss, dark), COLOR.r));
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
