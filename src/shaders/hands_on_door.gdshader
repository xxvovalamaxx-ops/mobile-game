shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;
// Marks on something that moves: like mark.gdshader, but where they are worn thin is a matter of the wood, not of the world,
// so they stay as they are while the door swings.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform float strength = 1.0;
uniform float roughness = 0.95;

varying vec3 wpos;
varying vec3 lpos;

void vertex() {
	lpos = VERTEX;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n = texture(noise_tex, lpos.xy * 0.7 + lpos.z * 9.0).r;
	vec4 tex = texture(albedo_tex, UV);
	ALBEDO = tex.rgb;
	ALPHA = strength * tex.a * smoothstep(0.15, 0.5, n);
	ROUGHNESS = roughness;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
