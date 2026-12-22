shader_type spatial;
// Roots and dead twigs on the corridor's floor. UV.x runs once round the wood,
// UV.y along it in metres. Vertex colour: r = chance.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm);
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec2 ux = dFdx(UV);
	vec2 uy = dFdy(UV);
	float turn = sign(ux.x * uy.y - uy.x * ux.y);
	vec3 t = normalize((px * uy.y - py * ux.y) * turn + vec3(1e-7, 0.0, 0.0));
	vec3 b = normalize((px * uy.x - py * ux.x) * turn + vec3(0.0, 0.0, 1e-7));
	// Off to the side of the scan without its moss.
	vec2 uv = vec2(UV.x * 0.22 + COLOR.r * 0.07, UV.y * 2.6 + COLOR.r * 7.0);
	vec3 scan = texture(albedo_tex, uv).rgb;
	float lum = dot(scan, vec3(0.3, 0.59, 0.11));
	float patchy = texture(noise_tex, wpos.xz * 1.7 + wpos.y).r;
	vec3 col = mix(vec3(0.62, 0.47, 0.34), vec3(0.60, 0.54, 0.45), smoothstep(0.35, 0.65, patchy)) * (0.10 + lum * 1.15);
	// Dust and mould have settled on top of it; the underside is in its own shade.
	col = mix(col, vec3(0.085, 0.066, 0.045), smoothstep(0.2, 0.9, n.y) * smoothstep(0.4, 0.65, patchy) * 0.6);
	vec3 m = normal_from_rg(texture(normal_tex, uv).rg, 1.5);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	float open = smoothstep(-0.7, 0.5, n.y);
	ALBEDO = col * mix(0.35, 1.0, open);
	AO = mix(0.3, 1.0, open);
	ROUGHNESS = 0.82;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, bumped);
}
