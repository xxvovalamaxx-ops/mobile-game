shader_type spatial;
render_mode cull_disabled;
// Thin wet hair: strips that hang from the skull and lag behind it.

#include "res://src/shaders/baked.gdshaderinc"

uniform vec3 tint = vec3(0.1, 0.08, 0.06);
varying vec3 wpos;
varying vec3 strand;
varying float lane;

void vertex() {
	lane = COLOR.r;
	float loose = UV.y * UV.y;
	VERTEX += vec3(sin(TIME * 1.3 + lane * 40.0), 0.0, cos(TIME * 1.1 + lane * 31.0)) * 0.006 * loose;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	strand = normalize((MODELVIEW_MATRIX * vec4(0.0, -1.0, 0.0, 0.0)).xyz + NORMAL * 0.2);
}

void fragment() {
	float edge = abs(UV.x - 0.5) * 2.0;
	ALBEDO = tint * (0.5 + 0.9 * lane) * mix(1.0, 0.6, UV.y);
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ALPHA = 1.0 - smoothstep(0.55, 1.0, edge + UV.y * 0.35);
	ROUGHNESS = 0.42;
	SPECULAR = 0.1;
	vec4 air = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
	IRRADIANCE = vec4(air.rgb * 0.35, air.a);
	RADIANCE = vec4(air.rgb * 0.1, air.a);
}

void light() {
	vec3 lamp = LIGHT_COLOR * ATTENUATION;
	float tl = dot(strand, LIGHT);
	float tv = dot(strand, VIEW);
	float sl = sqrt(max(0.0, 1.0 - tl * tl));
	float shine = pow(max(0.0, sl * sqrt(max(0.0, 1.0 - tv * tv)) - tl * tv), 40.0);
	DIFFUSE_LIGHT += lamp * sl * 0.22 / PI;
	SPECULAR_LIGHT += lamp * shine * 0.012 * (0.3 + lane);
}
