shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;
// Broken window glass lying on a shelf: green along the break (vertex alpha), dusty on top.
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D film_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 body : source_color = vec3(0.3, 0.42, 0.37);
uniform vec3 edge : source_color = vec3(0.33, 0.41, 0.375);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float film = texture(film_tex, wpos.xz * 1.9).b;
	float fine = texture(film_tex, wpos.xz * vec2(9.0, 13.0) + wpos.y * 7.0).b;
	float dust = smoothstep(0.2, 0.8, film * 0.6 + fine * 0.4);
	float graze = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	// The face: clear green window glass with a thin film of dust. The break: brighter green, with a few facets that flash.
	vec3 face = mix(body, vec3(0.2, 0.205, 0.18), dust * 0.6);
	vec3 rim = mix(edge * 0.45, edge * 1.5, smoothstep(0.35, 0.75, fine));
	ALBEDO = mix(face, rim, COLOR.a);
	ALPHA = mix(0.2 + dust * 0.14 + graze * 0.45, 0.85, COLOR.a);
	NORMAL = normalize(NORMAL + (vec3(fine, film, texture(film_tex, wpos.zx * 21.0).b) - 0.5) * mix(0.05, 0.7, COLOR.a));
	ROUGHNESS = mix(0.1 + dust * 0.16, 0.12, COLOR.a);
	SPECULAR = 0.9;
	METALLIC = 0.0;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
