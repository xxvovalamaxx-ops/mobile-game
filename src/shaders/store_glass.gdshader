shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;
// Broken window glass lying on a shelf: green along the break (vertex alpha), dusty on top.
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D film_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 body : source_color = vec3(0.2, 0.235, 0.22);
uniform vec3 edge : source_color = vec3(0.33, 0.41, 0.375);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float film = texture(film_tex, wpos.xz * 1.9).b;
	float graze = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	ALBEDO = mix(body * 0.7 + vec3(0.075, 0.07, 0.058) * film * film, edge * (0.4 + 0.5 * film), COLOR.a);
	ALPHA = mix(0.2 + film * film * 0.34 + graze * 0.5, 0.92, COLOR.a);
	ROUGHNESS = mix(0.04 + film * 0.12, 0.2, COLOR.a);
	SPECULAR = 0.65;
	METALLIC = 0.0;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
