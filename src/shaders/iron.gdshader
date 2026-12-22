shader_type spatial;
// Door iron (src/world/iron.gd): one sheet for all of it, worked out in
// tools/models/iron_maps.py. The sheet's alpha says in which order the coat lets
// go, so one picture serves every age between primed and rusted through.
//
// Vertex colour: r how much more coat has gone than the sheet shows, g tone
// (half is as painted), b how far brass has been handled bright, a which patch
// of noise this piece uses.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 paint = texture(albedo_tex, UV);
	vec3 orm = texture(orm_tex, UV).rgb;
	vec2 at = UV * 9.0 + COLOR.a * vec2(3.7, 7.3);
	float broad = texture(noise_tex, at).r;
	float fine = texture(noise_tex, at * 7.0).r;

	// Coat that has gone since: brown first, with a ragged edge.
	float gone = smoothstep(-0.05, 0.05, COLOR.r * 1.15 - paint.a - (fine - 0.5) * 0.35) * step(0.012, paint.a) * step(0.01, COLOR.r);
	vec3 rust = mix(vec3(0.021, 0.0135, 0.0105), vec3(0.078, 0.043, 0.027), smoothstep(0.34, 0.74, broad * 0.4 + fine * 0.6));
	vec3 col = mix(paint.rgb, rust, gone);
	float metal = orm.b * (1.0 - gone);
	float rough = mix(orm.g, 0.9, gone);
	// Brass: where palms went it is yellow still.
	float bright = metal * clamp(COLOR.b * 1.6 - 0.8 + broad * 0.7, 0.0, 1.0);
	col = mix(col, vec3(0.33, 0.225, 0.105), bright * 0.75);
	rough = mix(rough, 0.30, bright * 0.8);

	ALBEDO = col * (0.35 + 1.3 * COLOR.g) * (0.86 + 0.28 * broad);
	METALLIC = metal * 0.7;
	ROUGHNESS = rough;
	SPECULAR = mix(0.35, 0.5, metal);
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.55;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	rg += (vec2(texture(noise_tex, at * 7.0 + vec2(0.02, 0.0)).r, fine) - vec2(fine, texture(noise_tex, at * 7.0 + vec2(0.0, 0.02)).r)) * gone * 1.6;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
