shader_type spatial;
// The dressing-table mirror: its silver has crept back from the edge in brown islands
// and gone milky in the middle; what it gives back is a room seen through breath.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = vec2(wpos.z - 3.17, wpos.y - 3.955);        // from the bottom edge of the glass, metres
	float broad = texture(noise_tex, p * 0.9 + 0.2).r;
	float mid = texture(noise_tex, p * 4.1).r;
	float fine = texture(noise_tex, p * 21.0).r;
	float run = texture(noise_tex, vec2(p.x * 7.0, p.y * 0.45)).r;
	float rim = min(min(0.27 - abs(p.x), p.y), 0.80 - p.y - 1.9 * p.x * p.x);
	float silver = smoothstep(0.0, 0.035, rim + (mid - 0.62) * 0.17 + (fine - 0.5) * 0.05 + 0.012);
	silver *= smoothstep(0.70, 0.64, fine * 0.55 + mid * 0.45);
	float film = clamp(0.60 + 0.34 * smoothstep(0.35, 0.7, broad * 0.5 + run * 0.5) + 0.35 * smoothstep(0.25, 0.0, p.y), 0.0, 0.96);
	vec3 back = mix(vec3(0.030, 0.021, 0.013), vec3(0.085, 0.058, 0.032), fine);
	ALBEDO = mix(back, mix(vec3(0.26, 0.27, 0.245), vec3(0.088, 0.081, 0.064), film), silver);
	METALLIC = silver * (1.0 - film);
	ROUGHNESS = mix(0.6, mix(0.22, 0.80, film), silver);
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
