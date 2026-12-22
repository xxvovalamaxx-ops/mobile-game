shader_type spatial;
// Crumbs of plaster, flakes of paint and chips of stone on the corridor's floor,
// through a MultiMesh. Instance colour: rgb, a = how much light gets to it.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying flat vec4 tone;
varying vec4 daylight;
varying vec3 at;

void vertex() {
	tone = COLOR;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at = wp;
	daylight = air_light_at(wp, normalize(mat3(MODEL_MATRIX) * NORMAL));
}

void fragment() {
	float rough = texture(noise_tex, at.xz * 7.0 + at.y * 5.0).r;
	ALBEDO = tone.rgb * mix(0.45, 1.3, smoothstep(0.3, 0.7, rough)) * tone.a;
	ROUGHNESS = 0.92;
	SPECULAR = 0.3;
	AO = tone.a;
	IRRADIANCE = daylight;
}
