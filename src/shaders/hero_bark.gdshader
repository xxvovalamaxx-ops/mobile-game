shader_type spatial;
// Roots and dead twigs on the corridor's floor (tools/models/corridor_floor.py).
// UV.x runs once round the wood, UV.y along it in metres. Vertex colour: r = chance,
// g = near the heart of the mound, where moss sits on it, b = height above what it lies on.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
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
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec2 ux = dFdx(UV);
	vec2 uy = dFdy(UV);
	float turn = sign(ux.x * uy.y - uy.x * ux.y);
	vec3 t = normalize((px * uy.y - py * ux.y) * turn + vec3(1e-7, 0.0, 0.0));
	vec3 b = normalize((px * uy.x - py * ux.x) * turn + vec3(0.0, 0.0, 1e-7));
	// The strands wind a little as they go.
	vec2 uv = vec2(UV.x + UV.y * (vcol.r - 0.5) * 1.2, UV.y * 2.3 + vcol.r * 7.0);
	vec3 col = texture(albedo_tex, uv).rgb;
	float patchy = texture(noise_tex, wpos.xz * 1.9 + wpos.y).r;
	float fine = texture(noise_tex, wpos.xz * 6.0 + wpos.y * 3.0).r;
	float lum = dot(col, vec3(0.3, 0.59, 0.11));
	col = mix(col, vec3(lum) * vec3(1.05, 1.0, 0.86), 0.35 * smoothstep(0.4, 0.7, patchy)) * mix(vec3(0.22, 0.19, 0.15), vec3(0.58, 0.53, 0.43), vcol.r * 0.4 + patchy * 0.7);
	// Moss on its back, thickest by the wall; mud where it lies on the ground.
	float moss = smoothstep(0.52, 0.72, vcol.g * 0.66 + smoothstep(-0.1, 0.9, n.y) * 0.36 + (patchy - 0.5) * 1.0 + (fine - 0.5) * 0.6 - lum * 0.5);
	vec3 green = texture(moss_albedo, wpos.xz * 3.7).rgb;
	col = mix(col, green * mix(vec3(0.34, 0.38, 0.17), vec3(0.62, 0.66, 0.30), smoothstep(0.1, 0.5, green.g)), moss * 0.92);
	float mud = 1.0 - smoothstep(0.05, 0.55, vcol.b + (fine - 0.5) * 0.7 + (patchy - 0.5) * 0.3);
	col = mix(col, vec3(0.040, 0.029, 0.018) * mix(0.7, 1.4, fine), mud * 0.92);
	vec3 m = normal_from_rg(texture(normal_tex, uv).rg, mix(1.35, 0.5, max(moss, mud)));
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	float open = smoothstep(-0.8, 0.45, n.y);
	ALBEDO = col * mix(0.3, 1.0, open);
	AO = mix(0.3, 1.0, open);
	ROUGHNESS = mix(mix(0.74, 0.95, moss), 0.45, mud);
	SPECULAR = 0.35;
	IRRADIANCE = air_light_at(wpos, bumped);
}
