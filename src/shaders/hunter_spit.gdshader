shader_type spatial;
render_mode cull_back, blend_mix, depth_draw_never;
// Strings of spit: next to nothing until a light catches them.

#include "res://src/shaders/baked.gdshaderinc"

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = vec3(0.30, 0.27, 0.22);
	ROUGHNESS = 0.08;
	SPECULAR = 0.6;
	ALPHA = 0.42;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
