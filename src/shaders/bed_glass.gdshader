shader_type spatial;
render_mode cull_disabled, depth_draw_never;
// The water glass on the little table: fifty years of dust on it, and a white ring where the water went.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 local;
varying vec3 wpos;

void vertex() {
	local = VERTEX;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float round = atan(local.z, local.x) * 0.16;
	float fine = texture(noise_tex, vec2(round * 9.0, local.y * 26.0)).r;
	float broad = texture(noise_tex, vec2(round * 2.0, local.y * 5.0) + 0.3).r;
	vec3 n = NORMAL;      // (the engine has turned it already where a back is showing)
	float edge = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 2.5);
	float ring = smoothstep(0.006, 0.0, abs(local.y - 0.062 - 0.004 * broad)) * (0.4 + 0.6 * fine);
	float low = smoothstep(0.060, 0.012, local.y) * 0.30;      // what the water left as it sank
	float dust = clamp(0.10 + 0.30 * smoothstep(0.35, 0.7, broad * 0.6 + fine * 0.4) + ring * 0.55 + low * (0.5 + fine), 0.0, 0.85);
	ALBEDO = mix(vec3(0.030, 0.036, 0.032), vec3(0.30, 0.29, 0.25), dust);
	ALPHA = clamp(dust * 0.75 + 0.10 + 0.55 * edge, 0.0, 0.92);
	ROUGHNESS = mix(0.10, 0.85, dust);
	SPECULAR = 0.6;
	NORMAL = n;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
