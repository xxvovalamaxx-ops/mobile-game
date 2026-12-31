shader_type spatial;
render_mode cull_disabled;
// The clinic's street wall (tools/models/front_wall.py): one picture of the whole face, in metres, and a scan
// laid over it for whoever comes close. The mesh gives the depth, the pictures say what is there.

#include "res://src/shaders/street_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/rain.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D map_albedo : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D map_normal : hint_normal, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D map_data : repeat_disable, filter_linear_mipmap;      // open sky, wet, moss
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec4 map_rect = vec4(-0.15, -0.12, 16.384, 6.656);
const float FACE = 14.1;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm);
	// Round the corner of the house the picture runs on, mirrored; into a hole it is pushed sideways instead of smeared.
	float side = wpos.x < 8.0 ? 1.0 : -1.0;
	vec2 p = vec2(wpos.x + (FACE - wpos.z) * side, wpos.y);
	vec2 at = vec2((p.x - map_rect.x) / map_rect.z, 1.0 - (p.y - map_rect.y) / map_rect.w);
	vec3 col = texture(map_albedo, at).rgb;
	vec3 m = normal_from_rg(texture(map_normal, at).rg, 1.0);
	vec3 data = texture(map_data, at).rgb;
	float close = clamp(1.5 - length(VERTEX) / 2.6, 0.0, 1.0);
	if (close > 0.0) {
		vec2 q = p / 0.52;
		vec2 dx = dFdx(q);
		vec2 dy = dFdy(q);
		float grit = dot(textureGrad(stone_albedo, q, dx, dy).rgb, vec3(6.5));
		float tuft = dot(textureGrad(moss_albedo, q * 2.6, dx * 2.6, dy * 2.6).rgb, vec3(2.4));
		col *= mix(1.0, clamp(mix(0.62 + 0.38 * grit, tuft, smoothstep(0.2, 0.7, data.b)), 0.4, 1.7), close);
		m.xy += (textureGrad(stone_normal, q, dx, dy).rg * 2.0 - 1.0) * 0.5 * close;
	}
	vec3 t = normalize(vec3(abs(n.z), 0.0, 0.0) + vec3(0.0, 0.0, n.x) + vec3(1e-4, 0.0, 0.0));
	vec3 bumped = normalize(t * m.x + vec3(0.0, 1.0, 0.0) * m.y + n * m.z);
	// Rain runs down it in threads that follow the old stains; between them the render has drunk its fill as well.
	float thread = texture(noise_tex, vec2(p.x * 1.7, p.y * 0.085)).r * 0.65 + texture(noise_tex, vec2(p.x * 5.3, p.y * 0.31)).r * 0.35;
	float wet = rain_reaches(wpos) * clamp(0.40 + 0.75 * smoothstep(0.40, 0.62, thread + 0.25 * data.g), 0.0, 1.0);
	col = soaked(col, wet * 0.85);
	float gloss = max(data.g, wet * 0.8) * (1.0 - data.b);
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = mix(0.9, mix(0.48, 0.55, as_day), gloss);
	SPECULAR = mix(0.4, 0.3, as_day);
	AO = data.r;
	AO_LIGHT_AFFECT = real_sky > 0.5 ? 0.15 : 0.7;      // real shadows shade the real beam
	IRRADIANCE = vec4(street_light(n, bumped, 1.0), 1.0);
	EMISSION = street_gleam(look, bumped, 0.28 * gloss, data.r) + col * street_bounce(n, data.r);
}
