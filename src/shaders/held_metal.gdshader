shader_type spatial;
render_mode cull_back;
// The torch in the hand: its own worn paint, and the shade of the fingers on it
// (baked per corner, because its page is wrapped round it twice).

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : hint_default_white, repeat_enable, filter_linear_mipmap;
uniform float shade_amount = 1.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 orm = texture(orm_tex, UV).rgb;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	float shade = mix(1.0, vcol.r, shade_amount);
	ALBEDO = texture(albedo_tex, UV).rgb * mix(0.55, 1.0, shade);
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.5;
	AO = orm.r * shade;
	AO_LIGHT_AFFECT = 0.7;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
