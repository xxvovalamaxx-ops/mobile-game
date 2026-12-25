shader_type spatial;
render_mode cull_disabled;
// The clinic's sign: enamel on sheet iron. The lettering is the picture it always was; the years are laid over it:
// rust eating in from the rim, the screws and the chips, its runs, and the green of the wall.

#include "res://src/shaders/street_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D sign_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D rust_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_normal : hint_normal, repeat_enable, filter_linear_mipmap;

void fragment() {
	vec2 p = UV * vec2(2.56, 0.48);
	vec3 enamel = texture(sign_tex, UV).rgb;
	vec3 noise = vec3(texture(noise_tex, p * 0.7 + 0.2).r, texture(noise_tex, p * 2.9).r, texture(noise_tex, p * 9.0).r);
	vec2 rim = min(UV, 1.0 - UV) * vec2(2.56, 0.48);
	float ate = min(rim.x, rim.y);
	float gone = noise.x * 0.55 + noise.y * 0.35 + noise.z * 0.14 - 0.62 + 0.24 * exp(-ate / 0.035) + 0.12 * smoothstep(0.75, 1.0, UV.x);
	// Rain has carried it down from every bare place.
	float above = texture(noise_tex, vec2(p.x * 0.7 + 0.2, (p.y - 0.10) * 0.7 + 0.2)).r * 0.55 + texture(noise_tex, vec2(p.x * 2.9, (p.y - 0.10) * 2.9)).r * 0.35 - 0.50;
	float run = smoothstep(0.0, 0.10, above) * smoothstep(0.35, 0.62, texture(noise_tex, vec2(p.x * 7.0, p.y * 0.5)).r);
	vec3 col = enamel * vec3(0.60, 0.585, 0.50) * (0.62 + 0.55 * noise.x);
	col *= mix(vec3(1.0), vec3(0.62, 0.36, 0.17), clamp(run * 0.95, 0.0, 1.0));
	col *= 1.0 - 0.35 * smoothstep(0.4, 0.7, texture(noise_tex, vec2(p.x * 3.3, p.y * 0.35 + 0.4)).r);
	float bare = smoothstep(0.0, 0.025, gone);
	vec3 rust = texture(rust_albedo, p / 0.45).rgb / vec3(0.186, 0.159, 0.093);
	col = mix(col, mix(vec3(0.045, 0.021, 0.013), vec3(0.150, 0.062, 0.025), noise.y) * mix(vec3(1.0), rust, 0.6), bare);
	col *= 1.0 - 0.5 * smoothstep(-0.03, 0.0, gone) * (1.0 - bare);
	vec3 n = normalize(NORMAL);
	vec3 t = normalize(cross(vec3(0.0, 1.0, 0.0), n));
	vec2 m = (texture(rust_normal, p / 0.45).rg * 2.0 - 1.0) * bare * 0.8;
	vec3 bumped = normalize(n + t * m.x + cross(n, t) * m.y);
	NORMAL = bumped;
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 wb = (INV_VIEW_MATRIX * vec4(bumped, 0.0)).xyz;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	ALBEDO = col;
	ROUGHNESS = mix(0.4, 0.9, bare);
	AO = COLOR.a;
	IRRADIANCE = vec4(street_light(wn, wb, 1.0), 1.0);
	EMISSION = street_gleam(look, wb, 0.5 * (1.0 - bare), COLOR.a) + col * street_bounce(wn, COLOR.a);
}
