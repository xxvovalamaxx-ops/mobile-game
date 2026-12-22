shader_type spatial;
// The mirror over the exam room's sink: its silver has crept away from the rim in black
// islands, and dust and spray lie over what is left. UV 0..1 over the glass.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n1 = texture(noise_tex, UV * vec2(0.9, 1.25) + 0.2).r;
	float n2 = texture(noise_tex, UV * vec2(5.0, 7.0)).r;
	float run = texture(noise_tex, vec2(UV.x * 9.0, UV.y * 0.5)).r;
	vec2 rim = min(UV, 1.0 - UV) * vec2(1.0, 1.35);
	float silver = smoothstep(0.0, 0.05, min(rim.x, rim.y) + (n1 - 0.62) * 0.5 + (n2 - 0.5) * 0.28 + 0.03);
	float film = clamp(smoothstep(0.3, 0.75, n2 * 0.4 + n1 * 0.4 + run * 0.25) * 0.7 + 0.15, 0.0, 1.0);
	float cut = COLOR.g;
	vec3 col = mix(vec3(0.014, 0.012, 0.01), vec3(0.62, 0.66, 0.63), silver);
	METALLIC = silver * (1.0 - film * 0.75) * step(cut, 0.6);
	ALBEDO = mix(mix(col, vec3(0.17, 0.16, 0.13), film * 0.6), vec3(0.3, 0.38, 0.33), step(0.6, cut));
	ROUGHNESS = mix(0.05, 0.5, film);
	SPECULAR = 0.5;
	AO = COLOR.r;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
