shader_type spatial;
render_mode cull_disabled;
// What the family left: our own models (tools/models/living_*.py) with their
// baked maps, and over them one small tiling detail (paper grain or weave), so a
// 1k atlas still has something to show when your face is 25 cm away.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform sampler2D detail_tex : hint_default_white, repeat_enable, filter_linear_mipmap;   // rg lean, b height
uniform vec3 tint : source_color = vec3(1.0);
uniform float detail_repeats = 14.0;   // tiles across the atlas
uniform float detail = 1.0;
uniform float through = 0.0;           // light that comes through from behind: a lampshade, paper

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 col = texture(albedo_tex, UV).rgb * tint;
	vec3 arm = texture(arm_tex, UV).rgb;
	vec3 fine = texture(detail_tex, UV * detail_repeats).rgb - 0.5;      // averages to nothing far away
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0 + fine.rg * detail;
	vec3 lean = TANGENT * rg.x + BINORMAL * rg.y;
	lean = dot(lean, lean) < 4.0 ? lean : vec3(0.0);      // a seam no wider than a thread has no direction, and would sparkle
	NORMAL = normalize(lean + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.06)));
	ALBEDO = col * clamp(1.0 + fine.b * 1.5 * detail, 0.4, 1.7);
	ROUGHNESS = clamp(arm.g - fine.b * 0.25 * detail, 0.05, 1.0);
	METALLIC = arm.b;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.45;
	SPECULAR = 0.4;
	vec3 n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	IRRADIANCE = air_light_at(wpos, n);
	if (through > 0.0) {
		vec4 behind = air_light_at(wpos - n * 0.2, -n);
		EMISSION = col * behind.rgb * behind.a * through;
	}
}
