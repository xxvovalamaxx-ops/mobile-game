shader_type spatial;
render_mode cull_back;
// Something small enough to pick up: its own maps, and the daylight that
// reaches the spot it stands on. Vertex colour darkens what lies deep (a peach
// at the back of the jar), before the maps are lit.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap;

varying vec3 wpos;

const float SHINE = 1.0;
#include "res://src/shaders/item_light.gdshaderinc"

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 arm = texture(arm_tex, UV).rgb;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	// The hollows are dark whatever the light: at this size nothing else would show them.
	ALBEDO = texture(albedo_tex, UV).rgb * COLOR.rgb * mix(0.45, 1.0, arm.r);
	ROUGHNESS = arm.g;
	METALLIC = arm.b;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.5;
	SPECULAR = 0.45;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
