shader_type spatial;
// A place where the paper and the plaster under it were cut: its own colour,
// alpha and relief laid over the wall (tools/models/bed_frame.py).

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = c.rgb;
	ALPHA = c.a;
	ROUGHNESS = 0.95;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
