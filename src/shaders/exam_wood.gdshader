shader_type spatial;
render_mode cull_disabled;
// The doctor's desk: walnut veneer under dark varnish that has crazed and flaked, down to
// grey wood where the wet stood. UV in metres, the grain along U.
// Vertex colour: r how open the spot is, g how far gone, b dust.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 varnish = vec3(0.062, 0.0335, 0.0185);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 face = NORMAL;      // the engine has already turned it on a back face
	vec3 up_n = (INV_VIEW_MATRIX * vec4(face, 0.0)).xyz;
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float near = clamp(1.4 - (length(dx) + length(dy)) / 0.003, 0.0, 1.0);
	float n1 = texture(noise_tex, UV * 1.4 + 0.33).r;
	float n2 = texture(noise_tex, UV * 9.5).r;
	float n3 = texture(noise_tex, UV * 49.0).r;
	// Growth rings cut on the slant, and the pores along them.
	float bow = texture(noise_tex, vec2(UV.x * 0.55, UV.y * 2.3)).r;
	float ring = 0.5 + 0.5 * sin((UV.y * 9.0 + bow * 5.5) * 6.2832);
	float grain = texture(noise_tex, vec2(UV.x * 1.3, UV.y * 47.0)).r;
	float pore = smoothstep(0.52, 0.7, texture(noise_tex, vec2(UV.x * 7.0, UV.y * 210.0)).r) * near;
	vec2 cuv = UV.yx / 0.23;
	vec3 cz = texture(craze_tex, cuv).rgb;
	float gone = COLOR.g * mix(0.5, 1.6, smoothstep(0.32, 0.66, n1 * 0.7 + n2 * 0.3)) - 0.05;
	float order = cz.g * 0.45 + smoothstep(0.28, 0.72, grain * 0.5 + n2 * 0.5) * 0.55;
	float soft = 0.015 + (length(dx) + length(dy)) * 6.0;
	float hold = smoothstep(gone - soft, gone + soft, order);
	vec3 dark = varnish * mix(0.55, 1.5, ring * 0.55 + grain * 0.45) * (0.85 + 0.3 * n2);
	dark *= 1.0 - 0.5 * pore;
	dark = mix(dark, vec3(0.13, 0.1, 0.07), smoothstep(0.55, 0.72, n1) * 0.4);       // the white bloom of damp in old varnish
	vec3 bare = mix(vec3(0.088, 0.066, 0.046), vec3(0.225, 0.185, 0.135), ring * 0.35 + grain * 0.65) * (1.0 - 0.4 * pore);
	bare = mix(bare, vec3(0.045, 0.035, 0.027), smoothstep(0.5, 0.8, n1 * 0.6 + COLOR.g * 0.3) * 0.6);
	vec3 col = mix(bare, dark, hold) * (1.0 - 0.45 * cz.r * near * hold);
	float e = 0.005;
	vec2 slope = vec2(texture(craze_tex, cuv + vec2(0.0, e)).g, texture(craze_tex, cuv + vec2(e, 0.0)).g) - cz.g;
	float lip = smoothstep(gone - 0.06, gone, order) * (1.0 - smoothstep(gone, gone + 0.06, order));
	vec2 m = vec2(-slope.x, slope.y) * lip * 5.0 * near + vec2(0.0, (grain - 0.5) * mix(1.3, 0.25, hold));
	float rough = mix(0.93, 0.36 + 0.3 * n1, hold);
	float dust = smoothstep(0.35, 0.95, up_n.y) * COLOR.b * smoothstep(0.15, 0.6, n2 * 0.5 + n3 * 0.25 + n1 * 0.45 - 0.1);
	col = mix(col, mix(vec3(0.085, 0.073, 0.055), vec3(0.165, 0.148, 0.115), n3), dust * 0.8);
	rough = mix(rough, 0.97, dust);
	float shut = COLOR.r;
	col *= mix(0.3, 1.0, smoothstep(0.08, 0.8, shut));
	vec3 n = normalize(TANGENT * m.x + BINORMAL * m.y + face);
	NORMAL = n;
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = mix(0.2, 0.45, hold) * (1.0 - 0.6 * dust);
	AO = shut;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
