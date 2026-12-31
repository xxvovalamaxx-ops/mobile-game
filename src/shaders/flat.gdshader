shader_type spatial;
// One plain colour, for small things that need nothing more.

#include "res://src/shaders/baked.gdshaderinc"

uniform vec3 color : source_color = vec3(0.5);
uniform float roughness = 0.7;
uniform float metallic = 0.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = color;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
