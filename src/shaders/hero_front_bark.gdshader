shader_type spatial;
render_mode cull_disabled;
// Wet bark: the yard's trees, their roots and what fell off them (tools/models/front_trees.py).
// UV: turns round, metres along. Vertex colour: r moss, g wet, b a tone of its own, a sky it sees.

#include "res://src/shaders/street_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tone = vec3(0.6);
uniform float birch = 0.0;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
	vec3 along = abs(NORMAL.y) > 0.9 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
	TANGENT = normalize(cross(along, NORMAL));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	vec3 n = normalize(wnrm);
	float big = texture(noise_tex, vec2(wpos.x + wpos.z, wpos.y * 0.5) * 0.5).r;
	float fine = texture(noise_tex, vec2(wpos.x + wpos.z, wpos.y) * 2.3).r;
	vec3 col = texture(albedo_tex, UV).rgb * tone * (0.72 + 0.5 * COLOR.b) * (0.6 + 0.8 * big);
	vec3 m = normal_from_rg(texture(normal_tex, UV).rg, 1.3);
	// The foot of an old birch is black and split; higher up only the scars are.
	float foot = birch * smoothstep(1.25, 0.15, wpos.y + (big - 0.5) * 2.6 + (fine - 0.5) * 1.3 + (dot(col, vec3(0.33)) - 0.25) * 1.2);
	col = mix(col, vec3(0.040, 0.034, 0.027) * (0.4 + 1.2 * fine), foot * 0.92);
	// Rain comes down the trunk in dark lanes.
	float lane = smoothstep(0.42, 0.66, texture(noise_tex, vec2(UV.x * 1.3 + COLOR.b, wpos.y * 0.07)).r);
	float wet = COLOR.g * lane;
	col *= 1.0 - 0.55 * wet;
	float tuft = dot(texture(moss_albedo, vec2(wpos.x + wpos.z, wpos.y) / 0.4).rgb, vec3(2.4));
	float green = COLOR.r * (0.4 + 0.9 * big) + (fine - 0.5) * 0.5;
	col = mix(col, col * vec3(0.55, 0.62, 0.3) + vec3(0.006, 0.008, 0.002), smoothstep(0.15, 0.5, green) * 0.8);
	col = mix(col, mix(vec3(0.018, 0.021, 0.008), vec3(0.078, 0.076, 0.026), smoothstep(0.5, 1.6, tuft)), smoothstep(0.48, 0.7, green));
	vec3 bumped = normalize(TANGENT * m.x + BINORMAL * m.y + NORMAL * m.z);
	NORMAL = bumped;
	vec3 wb = (INV_VIEW_MATRIX * vec4(bumped, 0.0)).xyz;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float mist = max(street_mist(wpos), 0.0);
	ALBEDO = col * (1.0 - mist);
	ROUGHNESS = mix(0.88, 0.45, wet);
	SPECULAR = 0.35;
	AO = COLOR.a;
	AO_LIGHT_AFFECT = real_sky > 0.5 ? 0.15 : 0.6;      // real shadows shade the real beam
	IRRADIANCE = vec4(street_light(n, wb, 1.0), 1.0);
	EMISSION = (street_gleam(look, wb, 0.45 * wet, COLOR.a) + col * street_bounce(n, COLOR.a)) * (1.0 - mist) + mist_towards(-look) * mist;
}
