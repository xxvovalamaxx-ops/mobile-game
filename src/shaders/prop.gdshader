shader_type spatial;
// Scanned wood and metal for boxy things built in code: doors, counters,
// boards, the fridge. Projected in object space so moving parts do not swim.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float tex_size = 1.2;
uniform float metallic = 0.0;
uniform float roughness_scale = 1.0;
uniform float grime = 0.5;
uniform float normal_strength = 1.0;
uniform float fade = 0.0;             // how far the paint has bleached towards grey
uniform float even = 0.0;             // 1 = one flat coat of paint, 0 = all the contrast of the scan
uniform bool upright_grain = false;   // turn the scan so its grain runs up the object
instance uniform float seed = 0.0;

varying vec3 opos;
varying vec3 onrm;
varying vec3 wpos;

void vertex() {
	opos = VERTEX;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	onrm = NORMAL;
}

void fragment() {
	vec3 n = normalize(onrm);
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, opos, uv, t, b);
	if (upright_grain && abs(n.y) < 0.5) {
		uv = vec2(-uv.y, uv.x);
		vec3 old_t = t;
		t = -b;
		b = old_t;
	}
	uv += vec2(seed * 0.37, seed * 0.73);
	vec2 tuv = uv / tex_size;
	vec3 arm = texture(arm_tex, tuv).rgb;
	float dirt = texture(noise_tex, uv * 0.35 + vec2(0.4, 0.8)).r;
	vec3 m = normal_from_rg(texture(normal_tex, tuv).rg, normal_strength);
	NORMAL = normalize(mat3(VIEW_MATRIX * MODEL_MATRIX) * normalize(t * m.x + b * m.y + n * m.z));
	vec3 scan = texture(albedo_tex, tuv).rgb;
	scan = mix(scan, vec3(dot(scan, vec3(0.3, 0.59, 0.11))), fade);
	scan = mix(scan, vec3(0.2, 0.2, 0.185), even);
	ALBEDO = scan * tint * mix(1.0, 0.45 + 0.9 * dirt, grime);
	ROUGHNESS = clamp(arm.g * roughness_scale, 0.05, 1.0);
	METALLIC = metallic * arm.b;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.5;
	SPECULAR = 0.4;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
