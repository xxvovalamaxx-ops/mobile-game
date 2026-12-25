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
// The scans are of things looked after. This is how much of fifty years to add: dye gone, grime in the hollows,
// rust on bare metal, dust on whatever faces up.
uniform float age = 0.0;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 own;          // the object's own space: its dirt goes where it goes

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	own = VERTEX;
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
	vec3 c = col.rgb;
	float rough = clamp(arm.g * roughness, 0.05, 1.0);
	float metal = arm.b * metallic;
	vec3 wn = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	if (age > 0.0) {
		float big = texture(noise_tex, own.xz * 0.9 + own.y * vec2(0.53, 0.31)).r;
		float mid = texture(noise_tex, own.xy * 3.1 + own.z * vec2(0.7, 1.3)).r;
		float fine = texture(noise_tex, own.yz * 11.0 + own.x * vec2(2.1, 1.7)).r;
		float lum = dot(c, vec3(0.3, 0.59, 0.11));
		c = mix(c, mix(vec3(lum) * vec3(1.05, 1.0, 0.88), c, 0.3), age);
		float grime = smoothstep(0.42, 0.66, mid * 0.55 + big * 0.45 + (1.0 - arm.r) * 0.35);
		c *= 1.0 - 0.6 * grime * age;
		float rust = metal * smoothstep(0.42, 0.56, fine * 0.4 + mid * 0.6) * age;
		c = mix(c, mix(vec3(0.045, 0.022, 0.013), vec3(0.15, 0.066, 0.03), fine), rust * 0.9);
		metal *= 1.0 - 0.9 * rust;
		float dust = (smoothstep(0.2, 0.95, wn.y) * (0.5 + 0.7 * big) + 0.12) * age;
		c = mix(c, vec3(0.15, 0.135, 0.105) * (0.7 + 0.6 * fine), clamp(dust * 0.75, 0.0, 0.85));
		rough = mix(rough, 0.92, clamp(max(dust, rust), 0.0, 1.0));
	}
	ALBEDO = c;
	ROUGHNESS = rough;
	METALLIC = metal;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.4;
	SPECULAR = 0.4;
	IRRADIANCE = air_light_at(wpos, wn);
}
