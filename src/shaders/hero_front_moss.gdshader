shader_type spatial;
render_mode cull_disabled;
// Moss in cushions along the ledges of the street side. Vertex colour: r how high in the cushion, a sky it sees.

#include "res://src/shaders/street_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm) * (FRONT_FACING ? 1.0 : -1.0);
	vec2 p;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, p, t, b);
	float near = clamp(1.4 - length(VERTEX) / 3.0, 0.0, 1.0);
	float f1 = texture(noise_tex, p * 15.0).r;
	float f2 = texture(noise_tex, p * 37.0 + 0.37).r;
	float fur = mix(0.5, smoothstep(0.3, 0.7, f1 * 0.5 + f2 * 0.5), near);
	// It ends in tufts, not where the triangles do.
	if (COLOR.r * 1.5 + (f1 - 0.5) * 0.9 + (texture(noise_tex, p * 5.0).r - 0.5) * 0.7 < 0.16) {
		discard;
	}
	float broad = texture(noise_tex, p * 0.9).r;
	float tuft = dot(texture(moss_albedo, p / 0.4).rgb, vec3(2.4));
	float tip = clamp(0.30 + COLOR.r * 0.55 + (fur - 0.5) * 0.8 + (tuft - 1.0) * 0.35, 0.0, 1.0);
	// Olive where it is wet, straw and brown where it has dried on the edge.
	vec3 top = mix(vec3(0.066, 0.078, 0.022), vec3(0.128, 0.108, 0.040), smoothstep(0.46, 0.70, broad));
	ALBEDO = mix(vec3(0.018, 0.020, 0.008), top, tip);
	vec2 lean = vec2(texture(noise_tex, p * 37.0 + vec2(0.39, 0.37)).r - f2, f2 - texture(noise_tex, p * 37.0 + vec2(0.37, 0.39)).r) * 6.0 * near;
	vec3 bumped = normalize(t * lean.x + b * lean.y + n);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ROUGHNESS = 1.0;
	SPECULAR = 0.15;
	AO = mix(COLOR.a, 1.0, 0.25) * (0.6 + 0.4 * tip);
	AO_LIGHT_AFFECT = real_sky > 0.5 ? 0.15 : 0.7;      // real shadows shade the real beam
	IRRADIANCE = vec4(street_light(n, bumped, 1.0), 1.0);
	EMISSION = ALBEDO * street_bounce(n, AO);
}
