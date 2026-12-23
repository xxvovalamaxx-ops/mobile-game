shader_type spatial;
render_mode cull_disabled;
// The last leaves on the yard's trees under a real sun: hero_front_leaf, and light that comes through the blade.
// The engine's BACKLIGHT goes black under a spot lamp in the mobile renderer, so it is done here.

#include "res://src/shaders/street_light.gdshaderinc"

uniform sampler2D leaf_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform float sway = 0.03;

varying vec3 wnrm;

void vertex() {
	float t = TIME * 1.7 + COLOR.r * 31.0;
	VERTEX += vec3(sin(t), sin(t * 1.31 + 1.0) * 0.6, cos(t * 0.83)) * sway * 0.12;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec4 leaf = texture(leaf_tex, UV, -0.8);
	if (leaf.a < 0.42) {
		discard;
	}
	vec3 n = normalize(wnrm) * (FRONT_FACING ? 1.0 : -1.0);
	float lum = dot(leaf.rgb, vec3(0.3, 0.59, 0.11));
	vec3 tint = mix(vec3(0.86, 0.95, 0.24), vec3(1.55, 1.18, 0.26), smoothstep(0.15, 0.6, COLOR.g));
	tint = mix(tint, vec3(0.95, 0.55, 0.24), smoothstep(0.62, 0.95, COLOR.g));
	ALBEDO = lum * tint * (0.75 + 0.6 * COLOR.b);
	ROUGHNESS = 0.55;
	SPECULAR = 0.35;
	AO = COLOR.a;
	AO_LIGHT_AFFECT = 0.0;
	IRRADIANCE = vec4(mix(street_sky(n), street_sky(-n) * vec3(1.25, 1.15, 0.5), 0.40), 1.0);
	// It lies in its own shadow otherwise, and no sun would ever shine through it.
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(beam_dir, 0.0)).xyz * 0.07;
}

void light() {
	float facing = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (max(facing, 0.0) + max(-facing, 0.0) * vec3(1.35, 1.20, 0.42) * 0.75) / PI;
	vec3 h = normalize(LIGHT + VIEW);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT * 0.05 * pow(max(dot(NORMAL, h), 0.0), 18.0) * max(facing, 0.0);
}
