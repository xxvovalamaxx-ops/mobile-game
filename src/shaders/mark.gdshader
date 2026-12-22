shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;
// Thin things on top of a surface: mud on a wall, the boards somebody has walked bare.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float strength = 1.0;
uniform float roughness = 0.95;
uniform float world_size = 0.0;      // above 0: lay the texture over the floor, and take the alpha from the vertex colour

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n = texture(noise_tex, wpos.xz * 0.7 + wpos.y).r;
	vec4 tex = texture(albedo_tex, world_size > 0.0 ? wpos.xz / world_size : UV);
	ALBEDO = tex.rgb * tint;
	ALPHA = strength * (world_size > 0.0 ? smoothstep(0.12, 0.7, COLOR.g * 0.95 + (n - 0.5) * 0.7) : tex.a * smoothstep(0.15, 0.5, n));
	ROUGHNESS = roughness;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
