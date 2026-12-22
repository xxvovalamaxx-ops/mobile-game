shader_type spatial;
// Bark and overgrown hide for round things (trunks, the creature, mounds):
// blended three-way projection so there are no seams on curved surfaces, with
// moss settling on whatever faces up.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 moss_tint : source_color = vec3(0.5);
uniform float tex_size = 1.0;
uniform float moss_amount = 0.4;
uniform float roughness = 0.9;
uniform float normal_strength = 1.0;
uniform float dull = 0.0;            // 1: what the scan had of colour has been washed out of it
instance uniform float seed = 0.0;

varying vec3 opos;
varying vec3 onrm;
varying float up;
varying vec3 wpos;

void vertex() {
	opos = VERTEX + vec3(seed * 0.31, seed * 0.17, seed * 0.53);
	onrm = NORMAL;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = normalize(mat3(MODEL_MATRIX) * NORMAL).y;
}

void fragment() {
	vec3 n = normalize(onrm);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= (w.x + w.y + w.z);
	vec3 p = opos / tex_size;
	vec3 col = texture(albedo_tex, p.zy).rgb * w.x + texture(albedo_tex, p.xz).rgb * w.y + texture(albedo_tex, p.xy).rgb * w.z;
	vec3 tx = normal_from_rg(texture(normal_tex, p.zy).rg, normal_strength);
	vec3 ty = normal_from_rg(texture(normal_tex, p.xz).rg, normal_strength);
	vec3 tz = normal_from_rg(texture(normal_tex, p.xy).rg, normal_strength);
	tx = vec3(tx.xy + n.zy, abs(tx.z) * n.x);
	ty = vec3(ty.xy + n.xz, abs(ty.z) * n.y);
	tz = vec3(tz.xy + n.xy, abs(tz.z) * n.z);
	vec3 on = normalize(tx.zyx * w.x + ty.xzy * w.y + tz.xyz * w.z);

	col = mix(col, dot(col, vec3(0.3, 0.59, 0.11)) * vec3(1.12, 1.0, 0.79), dull);

	float patchy = texture(noise_tex, p.xz * 0.23 + p.y * 0.11).r;
	float moss = smoothstep(0.72 - moss_amount * 0.5, 0.9 - moss_amount * 0.5, patchy * 0.7 + max(up, 0.0) * 0.45);
	vec3 moss_col = texture(moss_albedo, p.xz * 1.6 + p.y * 0.7).rgb * moss_tint;
	col = mix(col * tint, moss_col, moss * step(0.001, moss_amount));

	NORMAL = normalize(mat3(VIEW_MATRIX * MODEL_MATRIX) * on);
	ALBEDO = col;
	ROUGHNESS = roughness;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
