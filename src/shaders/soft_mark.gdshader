shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
// Soft rectangles laid on a surface: the shade under a thing that can be moved
// (baked light gives those none), the pale patch where a picture hung, the
// clean print where a pair of shoes stood. One MultiMesh draws them all.
// Instance colour: what it looks like, alpha how strong. Custom x: how soft its
// edge is (1 = fades from the middle), y: 1 = lies in the light, 0 = is shade.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying flat vec4 how;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	how = INSTANCE_CUSTOM;
}

void fragment() {
	vec2 q = abs(UV - 0.5) * 2.0;
	float ragged = (texture(noise_tex, wpos.xz * 1.9 + wpos.y * 1.7).r - 0.5) * 0.08 * how.y;
	vec2 fall = smoothstep(vec2(1.0), vec2(1.0 - max(how.x, 0.02)), q + ragged);
	ALBEDO = COLOR.rgb * how.y;
	ALPHA = clamp(fall.x * fall.y * COLOR.a, 0.0, 1.0);
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz) * vec4(vec3(how.y), 1.0);
}
