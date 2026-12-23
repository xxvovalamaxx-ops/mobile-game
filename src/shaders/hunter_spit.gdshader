shader_type spatial;
render_mode cull_back, blend_mix, depth_draw_never;
// Strings of spit: next to nothing until a light catches them.

#include "res://src/shaders/baked.gdshaderinc"

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = vec3(0.21, 0.19, 0.16);
	ROUGHNESS = 0.08;
	SPECULAR = 0.6;
	ALPHA = mix(0.20, 0.70, pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0));
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
