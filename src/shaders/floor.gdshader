shader_type spatial;
// Scanned floor with what a thousand years leave on it: drifts of leaf litter
// against the walls, moss in the damp, standing water that mirrors the light,
// and rings spreading where the roof drips.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/shell_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D arm_tex : hint_default_white, repeat_enable, filter_linear_mipmap;
uniform sampler2D litter_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D litter_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 litter_tint : source_color = vec3(0.8, 0.72, 0.6);
uniform float tex_size = 2.0;
uniform float moss_amount = 0.5;
uniform float wet_amount = 0.6;
uniform float litter_amount = 0.5;
uniform float base_roughness = 1.0;
uniform bool indoors = true;         // false: the yard, lit by the sun
// x0, z0, x1, z1 of the room: dirt gathers along its edges.
uniform vec4 room_rect = vec4(-1000.0, -1000.0, 1000.0, 1000.0);
uniform vec4 puddles[4];   // x, z, radius x, radius z (radius 0 = unused)
uniform vec4 ripples[4];   // x, z, age in seconds (negative = none), strength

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
	vec2 tuv = uv / tex_size;

	vec3 col = texture(albedo_tex, tuv).rgb * tint;
	vec2 nrg = texture(normal_tex, tuv).rg;
	vec3 arm = texture(arm_tex, tuv).rgb;
	float n_large = texture(noise_tex, wpos.xz * 0.06).r;
	float n_fine = texture(noise_tex, wpos.xz * 0.55 + vec2(0.3, 0.6)).r;
	float n_wet = texture(noise_tex, wpos.xz * 0.11 + vec2(0.71, 0.13)).r;
	float n_drift = texture(noise_tex, wpos.xz * 0.19 + vec2(0.52, 0.21)).r;

	float edge = min(min(wpos.x - room_rect.x, room_rect.z - wpos.x), min(wpos.z - room_rect.y, room_rect.w - wpos.z));
	float near_wall = 1.0 - smoothstep(0.0, 1.0, edge);

	float moss = smoothstep(0.68 - moss_amount * 0.3, 0.84 - moss_amount * 0.3, n_large + near_wall * 0.16 + (1.0 - arm.r) * 0.2);
	col = mix(col, texture(moss_albedo, tuv * 1.7).rgb * 0.5, moss * 0.8);

	// Leaf litter: the scan's own brightness breaks up the edge of each drift.
	vec3 lit_col = texture(litter_albedo, tuv * 1.25).rgb;
	float lum = dot(lit_col, vec3(0.33));
	float drift = n_drift * 0.62 + n_fine * 0.2 + near_wall * 0.26 + (lum - 0.2) * 0.5;
	float litter = smoothstep(0.66 - litter_amount * 0.34, 0.74 - litter_amount * 0.34, drift);
	col = mix(col, lit_col * litter_tint, litter);
	nrg = mix(nrg, texture(litter_normal, tuv * 1.25).rg, litter);

	float wet = smoothstep(0.46, 0.6, n_wet) * wet_amount;
	for (int i = 0; i < 4; i++) {
		if (puddles[i].z > 0.0) {
			vec2 d = (wpos.xz - puddles[i].xy) / puddles[i].zw;
			float r = length(d) + (n_fine - 0.5) * 0.35;
			wet = max(wet, 1.0 - smoothstep(0.75, 1.0, r));
		}
	}
	wet *= (1.0 - litter * 0.85) * (1.0 - moss * 0.5);
	// Water lies in the joints first, then covers the tile.
	float pool = smoothstep(0.55, 0.85, wet + (1.0 - arm.r) * 0.25);

	vec2 ring = vec2(0.0);
	for (int i = 0; i < 4; i++) {
		float age = ripples[i].z;
		if (age >= 0.0) {
			vec2 d = wpos.xz - ripples[i].xy;
			float r = length(d);
			float front = age * 0.42;
			float w = sin((r - front) * 70.0) * exp(-abs(r - front) * 16.0) * exp(-age * 1.7) * ripples[i].w;
			ring += d / max(r, 0.001) * w;
		}
	}

	vec3 m = normal_from_rg(nrg, mix(1.0, 0.1, pool));
	m.xy += ring * 0.6 * max(pool, 0.25);
	m = normalize(m);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);

	float contact = mix(0.5, 1.0, smoothstep(0.0, 0.55, edge));
	ALBEDO = col * mix(1.0, 0.42, wet) * contact;
	ROUGHNESS = mix(mix(arm.g * base_roughness, 0.3, wet), 0.03, pool);
	AO = arm.r * contact;
	AO_LIGHT_AFFECT = 0.5;
	SPECULAR = mix(0.45, 0.75, pool);
	IRRADIANCE = indoors ? shell_light_at(UV2, n, bumped) : vec4(0.0);
}
