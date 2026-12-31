shader_type spatial;
// Pipes, fittings, conduits, cables and roots of the corridor, all in one material.
// Vertex colour: rgb what it was painted, a how far the rust has got.
// The first UV holds numbers, not places: x roughness, y how much is still metal.
// From 10 up it is a ribbed bar instead: x - 10 metres along it, y once round it.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_normal : hint_normal, repeat_enable, filter_linear_mipmap;

uniform bool buried = false;          // in the fallen wing: lit by nothing but the torch

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wnrm);
	bool bar = UV.x > 5.0;
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	float n_mid = texture(noise_tex, uv * vec2(0.9, 1.3) + 0.21).r;
	float n_fine = texture(noise_tex, uv * 4.7 + vec2(0.71, 0.53)).r;
	vec3 scan = texture(rust_albedo, uv / (bar ? 0.13 : 0.55)).rgb;
	vec2 nrg = texture(rust_normal, uv / (bar ? 0.13 : 0.55)).rg;
	// Rust eats in from edges and joints, in scabs with a sharp border and an orange fringe.
	// On enamel it keeps to where it started (seams, bolts, caps), with a fine rash beyond;
	// a painted pipe goes in great scabs.
	float grit = texture(noise_tex, uv * 13.0 + 0.37).r;
	bool enamel = abs(UV.x - 0.5) < 0.02;
	float eaten = enamel ? vcol.a + (n_mid - 0.5) * 0.30 + (n_fine - 0.5) * 0.50 + (grit - 0.5) * 0.75 - 0.5
			: vcol.a + (n_mid - 0.5) * 0.9 + (n_fine - 0.5) * 0.55 + max(-n.y, 0.0) * 0.12 - 0.5;
	float soft = clamp(length(fwidth(wpos)) * 9.0, 0.02, 0.2);
	float rust = vcol.a > 0.02 ? smoothstep(-soft, soft, eaten) : 0.0;
	float fringe = vcol.a > 0.02 ? smoothstep(-0.16, 0.0, eaten) * (1.0 - rust) : 0.0;
	float worn = dot(scan, vec3(0.3, 0.59, 0.11));
	vec3 scab = mix(vec3(0.026, 0.017, 0.012), vec3(0.088, 0.045, 0.025), smoothstep(0.30, 0.75, n_mid * 0.35 + n_fine * 0.35 + worn * 0.7));
	scab = mix(scab, vec3(0.128, 0.060, 0.027), smoothstep(0.56, 0.78, grit * 0.6 + n_fine * 0.4) * 0.6);
	if (bar) {
		// Polished dark on the ribs, orange dust in the valleys between them.
		float rib = abs(fract((UV.x - 10.0) / 0.0150 - 0.41) - 0.5) * 2.0;
		scab = mix(scab * 0.75, vec3(0.022, 0.015, 0.012), smoothstep(0.35, 0.65, n_fine) * 0.7) * mix(1.45, 0.42, smoothstep(0.30, 0.62, rib) * (0.45 + n_fine)) * (0.45 + 0.6 * n_mid + 0.9 * grit * worn);
	}
	vec3 paint = vcol.rgb * (0.72 + 0.5 * n_mid) * mix(1.0, 0.7 + 0.6 * n_fine, step(0.02, vcol.a));
	paint = mix(paint, paint * vec3(0.72, 0.46, 0.28), fringe * 0.85);
	if (vcol.a <= 0.02) {
		// Glass, rubber, roots: grime in cloudy patches.
		paint *= 0.62 + 0.75 * smoothstep(0.30, 0.70, n_fine * 0.55 + grit * 0.45);
	}
	vec3 col = mix(paint, scab, rust);
	// Dust lies on whatever faces up.
	float dust = smoothstep(0.35, 0.9, n.y) * (0.5 + 0.5 * n_mid);
	col = mix(col, vec3(0.135, 0.128, 0.110), dust * (bar ? 0.25 : 0.7));
	// Years of drips have left dark runs down whatever hangs.
	col *= 1.0 - 0.35 * smoothstep(0.50, 0.75, texture(noise_tex, vec2((wpos.x + wpos.z) * 3.1, wpos.y * 0.35)).r) * (1.0 - rust) * (1.0 - abs(n.y));
	// What faces down keeps its cobwebs and soot, thickest in the corners.
	col *= 1.0 - 0.35 * smoothstep(0.4, 0.9, -n.y) * smoothstep(0.35, 0.65, n_fine * 0.6 + grit * 0.4);
	vec3 m = normal_from_rg(nrg, bar ? 2.0 : mix(0.30, 1.5, rust));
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
	ROUGHNESS = bar ? mix(0.62, 0.95, n_fine) : mix(mix(UV.x, 0.93, rust), 0.95, dust);
	METALLIC = bar ? 0.0 : UV.y * (1.0 - rust) * (1.0 - dust);
	SPECULAR = 0.45;
	IRRADIANCE = buried ? buried_light_at(wpos, bumped) : air_light_at(wpos, bumped);
	if (buried) {
		RADIANCE = vec4(IRRADIANCE.rgb * 0.5, 1.0);
	}
}
