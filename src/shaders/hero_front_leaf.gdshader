shader_type spatial;
render_mode cull_disabled;
// The last leaves on the yard's trees. Vertex colour: r a phase, g how far it has turned, b a tone, a sky it sees.

#include "res://src/shaders/street_light.gdshaderinc"

uniform sampler2D leaf_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform float sway = 0.03;

varying vec3 wnrm;

void vertex() {
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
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
	// From a tired green through ochre to brown.
	vec3 tint = mix(vec3(0.86, 0.95, 0.24), vec3(1.55, 1.18, 0.26), smoothstep(0.15, 0.6, COLOR.g));
	tint = mix(tint, vec3(0.95, 0.55, 0.24), smoothstep(0.62, 0.95, COLOR.g));
	vec3 col = lum * tint * (0.75 + 0.6 * COLOR.b);
	ALBEDO = col;
	ROUGHNESS = 0.55;
	SPECULAR = 0.35;
	AO = COLOR.a;
	// A thin leaf shows the light on both its faces.
	IRRADIANCE = vec4(mix(street_sky(n), street_sky(-n) * vec3(1.25, 1.15, 0.5), 0.40), 1.0);
}
