shader_type spatial;
render_mode cull_back;
// Scanned furniture: the model's own maps, a thousand years of dust, and the
// daylight that reaches the spot it stands on.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, repeat_enable, filter_linear_mipmap;
uniform vec4 tint : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float cutout = 0.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 col = texture(albedo_tex, UV) * tint;
	if (col.a < cutout) {
		discard;
	}
	vec3 arm = texture(arm_tex, UV).rgb;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	vec3 face = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + face * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = col.rgb;
	ROUGHNESS = clamp(arm.g * roughness, 0.05, 1.0);
	METALLIC = arm.b * metallic;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.4;
	SPECULAR = 0.4;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
