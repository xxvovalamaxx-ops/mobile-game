shader_type spatial;
render_mode cull_disabled;
// Bedding, clothes and the carpet of the bedroom (tools/models/bed_cloth.py). UV is
// metres on the cloth, UV2 a patch of folds.jpg: r how open to the air a fold is,
// g outer edges, b where dust can lie. Fifty years: yellowed where damp crept in, with
// a brown line where each wetting stopped, grey with dust on whatever faces up.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D weave_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D shape_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float print_size = 1.0;
uniform float stain = 0.6;
uniform float fade = 0.35;
uniform float weave = 1.0;
uniform float stripes = 0.0;
uniform float dusty = 1.0;
uniform float quilted = 0.0;      // stitched through in squares, wadding between

varying vec3 wpos;
varying float up;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = normalize(mat3(MODEL_MATRIX) * NORMAL).y;
}

void fragment() {
	vec3 form = texture(shape_tex, UV2).rgb;
	float broad = texture(noise_tex, UV * 0.55 + vec2(0.31, 0.12)).r;
	float mid = texture(noise_tex, UV * 2.7 + vec2(0.1, 0.7)).r;
	float fine = texture(noise_tex, UV * 17.0).r;
	vec3 col = texture(albedo_tex, UV / print_size).rgb * tint;
	if (stripes > 0.0) {
		float s = abs(fract(UV.x * 16.0) - 0.5);
		col *= mix(vec3(1.0), vec3(0.42, 0.46, 0.52), smoothstep(0.17, 0.14, s) * smoothstep(0.05, 0.08, s) * stripes);
	}
	float grey = dot(col, vec3(0.3, 0.59, 0.11));
	col = mix(col, vec3(grey) * vec3(1.06, 1.0, 0.87), fade * (0.5 + broad));
	// Each time it got wet it dried from the outside in.
	float w = broad + (mid - 0.5) * 0.28;
	float wet = smoothstep(0.50, 0.60, w);
	float line = smoothstep(0.475, 0.50, w) * smoothstep(0.545, 0.51, w) + 0.6 * smoothstep(0.60, 0.62, w) * smoothstep(0.66, 0.63, w);
	col *= mix(vec3(1.0), vec3(0.70, 0.58, 0.42), wet * stain);
	col *= mix(vec3(1.0), vec3(0.56, 0.38, 0.22), clamp(line, 0.0, 1.0) * stain * (0.4 + 0.7 * fine));
	float spots = smoothstep(0.66, 0.74, mid * 0.6 + fine * 0.4) * stain;
	col *= 1.0 - 0.5 * spots;
	col *= 0.80 + 0.36 * fine;
	// Dark in the folds, thin and pale along their backs.
	float deep = 1.0 - form.r;
	col *= 1.0 - 0.62 * smoothstep(0.12, 0.85, deep);
	col *= 1.0 + 0.16 * form.g;
	float face_up = FRONT_FACING ? up : -up;
	float dust = clamp(smoothstep(0.15, 0.95, face_up) * form.b * (0.26 + 0.20 * smoothstep(0.3, 0.8, mid * 0.6 + broad * 0.4)) + 0.05, 0.0, 0.6) * dusty;
	col = mix(col, vec3(0.200, 0.178, 0.142) * (0.78 + 0.4 * fine), dust);
	vec3 n = NORMAL;      // (the engine has turned it already where a back is showing)
	vec2 rg = (texture(weave_tex, UV / 0.04).rg * 2.0 - 1.0) * weave * (1.0 - 0.6 * dust);
	if (quilted > 0.0) {
		vec2 cell = UV / 0.135 + (vec2(mid, broad) - 0.5) * 0.45;
		vec2 s = abs(sin(PI * cell));
		vec2 slope = cos(PI * cell) * sign(sin(PI * cell)) * s.yx / (0.30 + s);
		rg += slope * 0.20 * quilted * (0.6 + 0.8 * mid);
		float seam = min(s.x, s.y);
		col *= 1.0 - 0.24 * quilted * smoothstep(0.16, 0.0, seam) * (0.4 + fine);
	}
	rg += (vec2(texture(noise_tex, UV * 6.1).r, texture(noise_tex, UV * 6.1 + 0.37).r) - 0.5) * 0.35;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + n * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = col;
	ROUGHNESS = 0.97;
	SPECULAR = 0.2;
	AO = form.r;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
