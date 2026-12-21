shader_type spatial;
// Wood, rusted metal, cloth, bark: two colours mixed by noise, optional grain
// and rust. Object-space projection so moving props do not swim.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color_a : source_color = vec3(0.3, 0.22, 0.14);
uniform vec3 color_b : source_color = vec3(0.18, 0.13, 0.09);
uniform vec3 rust_color : source_color = vec3(0.26, 0.11, 0.04);
uniform float noise_scale = 0.6;
uniform float grain = 0.0;
uniform float rust = 0.0;
uniform float roughness = 0.85;
uniform float metallic = 0.0;
instance uniform float seed = 0.0;

varying vec3 opos;
varying vec3 onrm;
varying vec3 wpos;

void vertex() {
	opos = VERTEX;
	onrm = NORMAL;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 an = abs(onrm);
	vec2 uv = an.y > 0.5 ? opos.xz : (an.x > 0.5 ? opos.zy : opos.xy);
	uv += vec2(seed * 0.37, seed * 0.73);
	vec2 guv = mix(uv, vec2(uv.x * 6.0, uv.y * 0.6), step(0.001, grain));
	float n = texture(noise_tex, guv * noise_scale).r;
	float n2 = texture(noise_tex, uv * noise_scale * 0.31 + vec2(0.4, 0.8)).r;
	vec3 col = mix(color_a, color_b, smoothstep(0.3, 0.7, mix(n2, n, 0.5 + grain * 0.5)));
	float r = smoothstep(0.62 - rust * 0.4, 0.74 - rust * 0.3, n2 * 0.6 + n * 0.4) * step(0.001, rust);
	col = mix(col, rust_color * (0.6 + 0.8 * n), r);
	ALBEDO = col;
	ROUGHNESS = mix(roughness, 0.95, r);
	METALLIC = metallic * (1.0 - r);
	SPECULAR = 0.4;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
