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
	vec3 rust = mix(vec3(0.026, 0.0172, 0.0132), vec3(0.060, 0.0365, 0.0245), smoothstep(0.30, 0.76, broad * 0.5 + fine * 0.5));
	vec3 col = mix(paint.rgb, rust, gone);
	float metal = orm.b * (1.0 - gone);
	float rough = mix(orm.g, 0.9, gone);
	// Brass: where palms went it is yellow still.
	float bright = metal * clamp(COLOR.b * 0.95 - 0.25 + broad * 0.42, 0.0, 1.0);
	col = mix(col, vec3(0.33, 0.225, 0.105), bright * 0.75);
	rough = mix(rough, 0.30, bright * 0.8);

	ALBEDO = col * (0.35 + 1.3 * COLOR.g) * (0.86 + 0.28 * broad);
	METALLIC = metal * 0.7;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.55;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	rg += (vec2(texture(noise_tex, at * 7.0 + vec2(0.02, 0.0)).r, fine) - vec2(fine, texture(noise_tex, at * 7.0 + vec2(0.0, 0.02)).r)) * gone * 1.6;
	rg *= mix(1.45, 1.0, metal);       // the sheet is a quarter of a millimetre to the texel: what it lost in crispness
	rg = rg / max(1.0, length(rg) * 1.03);
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (metal > 0.15) {
		// Brass by day is what it mirrors: the light that comes from over there, darker the duller it is.
		vec4 there = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz);
		RADIANCE = vec4(there.rgb * vec3(0.46, 0.36, 0.22) * (1.15 - rough), there.a);      // little of it, and yellow: the skin is brown
	}
}
