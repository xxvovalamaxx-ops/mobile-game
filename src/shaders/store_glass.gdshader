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
	float fine = texture(film_tex, wpos.xz * vec2(9.0, 13.0) + wpos.y * 7.0).b;
	float dust = smoothstep(0.2, 0.8, film * 0.6 + fine * 0.4);
	float graze = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	// The face: clear where it was wiped, grey where dust settled. The break: dark bottle green with a few bright facets.
	vec3 face = mix(body * 0.35, vec3(0.31, 0.3, 0.265), dust);
	vec3 rim = mix(body * vec3(0.2, 0.3, 0.26), edge, smoothstep(0.45, 0.8, fine));
	ALBEDO = mix(face, rim, COLOR.a);
	ALPHA = mix(0.16 + dust * 0.42 + graze * 0.4, 0.9, COLOR.a);
	NORMAL = normalize(NORMAL + (vec3(fine, film, texture(film_tex, wpos.zx * 21.0).b) - 0.5) * mix(0.06, 0.9, COLOR.a));
	ROUGHNESS = mix(0.16 + dust * 0.3, 0.14, COLOR.a);
	SPECULAR = 0.8;
	METALLIC = 0.0;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
