shader_type spatial;
// The clinic's letters over the door (src/world/canopy_sign.gd): white enamel on sheet iron, worked out texel by texel
// in tools/models/canopy_sign.py. An ordinary lit surface: the torch, and one day the sun, light it and shade the wall
// with it by themselves. Only the open sky is added by hand, as for everything in the yard.

#include "res://src/shaders/street_light.gdshaderinc"

uniform sampler2D albedo_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : repeat_disable, filter_linear_mipmap;

void fragment() {
	vec3 orm = texture(orm_tex, UV).rgb;
	vec2 m = texture(normal_tex, UV).rg * 2.0 - 1.0;
	vec3 n = normalize(NORMAL);
	vec3 bumped = normalize(TANGENT * m.x + BINORMAL * m.y + n * sqrt(max(1.0 - dot(m, m), 0.05)));
	float wet = 1.0 - as_day;
	NORMAL = bumped;
	ALBEDO = texture(albedo_tex, UV).rgb * mix(1.0, 0.72, wet * orm.g);        // rust drinks the rain and darkens, enamel sheds it
	ROUGHNESS = clamp(orm.g * mix(1.0, 0.62, wet), 0.14, 1.0);
	SPECULAR = 0.5;
	AO = orm.r;
	AO_LIGHT_AFFECT = real_sky > 0.5 ? 0.15 : 0.35;      // real shadows shade the real beam
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 wb = (INV_VIEW_MATRIX * vec4(bumped, 0.0)).xyz;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	IRRADIANCE = vec4(street_light(wn, wb, 0.45 + 0.55 * orm.r), 1.0);
	EMISSION = street_gleam(look, wb, (1.0 - orm.g) * 0.7, orm.r);
}
