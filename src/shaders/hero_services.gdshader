shader_type spatial;
// Pipes, fittings, conduits, cables and roots of the corridor, all in one material.
// Vertex colour: rgb what it was painted, a how far the rust has got.
// The first UV holds numbers, not places: x roughness, y how much is still metal.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_normal : hint_normal, repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm);
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	float n_mid = texture(noise_tex, uv * vec2(0.9, 1.3) + 0.21).r;
	float n_fine = texture(noise_tex, uv * 4.7 + vec2(0.71, 0.53)).r;
	vec3 scan = texture(rust_albedo, uv / 0.55).rgb;
	vec2 nrg = texture(rust_normal, uv / 0.55).rg;
	// Rust eats in from edges and joints, in scabs with a sharp border and an orange fringe.
	float eaten = COLOR.a + (n_mid - 0.5) * 0.9 + (n_fine - 0.5) * 0.55 + max(-n.y, 0.0) * 0.12 - 0.5;
	float soft = clamp(length(fwidth(wpos)) * 9.0, 0.02, 0.2);
	float rust = COLOR.a > 0.02 ? smoothstep(-soft, soft, eaten) : 0.0;
	float fringe = COLOR.a > 0.02 ? smoothstep(-0.16, 0.0, eaten) * (1.0 - rust) : 0.0;
	float worn = dot(scan, vec3(0.3, 0.59, 0.11));
	vec3 scab = mix(vec3(0.045, 0.026, 0.017), vec3(0.165, 0.072, 0.030), smoothstep(0.32, 0.72, n_fine * 0.6 + worn * 0.8));
	vec3 paint = COLOR.rgb * (0.72 + 0.5 * n_mid) * mix(1.0, 0.7 + 0.6 * n_fine, step(0.02, COLOR.a));
	paint = mix(paint, paint * vec3(0.72, 0.46, 0.28), fringe * 0.85);
	vec3 col = mix(paint, scab, rust);
	// Dust lies on whatever faces up.
	float dust = smoothstep(0.35, 0.9, n.y) * (0.5 + 0.5 * n_mid);
	col = mix(col, vec3(0.20, 0.185, 0.155), dust * 0.75);
	vec3 m = normal_from_rg(nrg, mix(0.35, 1.5, rust));
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	// The scab stands a hair proud of the paint.
	float h = rust * (0.6 + 0.6 * n_fine) * 0.0011;
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec3 r1 = cross(py, n);
	vec3 r2 = cross(n, px);
	float det = dot(px, r1);
	vec3 slope = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2) / max(abs(det), 1e-8);
	slope *= min(1.0, 1.1 / max(length(slope), 1e-4)) * (1.0 - smoothstep(0.002, 0.007, length(fwidth(wpos))));
	bumped = normalize(bumped - slope);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = mix(mix(UV.x, 0.93, rust), 0.95, dust);
	METALLIC = UV.y * (1.0 - rust) * (1.0 - dust);
	SPECULAR = 0.45;
	IRRADIANCE = air_light_at(wpos, bumped);
}
