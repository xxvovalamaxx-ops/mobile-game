shader_type spatial;
// A place where the paper and the plaster under it were cut: its own colour,
// alpha and relief laid over the wall (tools/models/bed_frame.py).

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	// Fifty years in lamp smoke and dust: as brown as the paper round it, and its edge no longer crisp.
	float wear = texture(noise_tex, UV * vec2(3.1, 1.6)).r;
	float fine = texture(noise_tex, UV * vec2(23.0, 11.0)).r;
	ALBEDO = c.rgb * vec3(0.50, 0.44, 0.345) * (0.62 + 0.5 * wear + 0.25 * fine);
	ALPHA = c.a * smoothstep(0.30, 0.52, c.a * 0.55 + wear * 0.35 + (fine - 0.5) * 0.5 + 0.10 + (1.0 - smoothstep(0.02, 0.12, dot(c.rgb, vec3(0.33)))));
	ROUGHNESS = 0.95;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
