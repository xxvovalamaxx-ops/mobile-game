shader_type spatial;
// The roots at the feet of the corridor's pillars (tools/models/roots.py): old wood
// whose bark has split and in places gone, moss on its back, mud where it lies.
// UV is metres of bark. Vertex colour: r = chance, g = moss, b = height above the
// ground over 4 cm, a = how open to the air.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D bark_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;      // a = how deep in a split
uniform sampler2D bark_nor : repeat_enable, filter_linear_mipmap_anisotropic;      // rg = slope, b = roughness
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	float up = dot(n, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec2 uv = UV * vec2(5.0, 2.5);
	vec4 bark = texture(bark_diff, uv);
	vec3 skin = texture(bark_nor, uv).rgb;
	float patchy = texture(noise_tex, wpos.xz * 1.7 + wpos.y).r;
	float fine = texture(noise_tex, wpos.xz * 9.0 + wpos.y * 5.0).r;
	// No two roots the same age, and none the same colour all along.
	vec3 col = bark.rgb * tint * mix(vec3(0.62, 0.58, 0.53), vec3(1.02, 0.98, 0.90), clamp(COLOR.r * 0.5 + patchy * 0.75 - 0.05, 0.0, 1.0));
	// Mud has crept up from the ground, furthest along the splits.
	float mud = 1.0 - smoothstep(0.04, 0.42, COLOR.b + (fine - 0.5) * 0.45 + (patchy - 0.5) * 0.25 - bark.a * 0.12);
	col = mix(col, mix(vec3(0.030, 0.021, 0.013), vec3(0.075, 0.054, 0.034), fine), mud * 0.88);
	// Moss sits on its back, in the lee, by the wall.
	float moss = smoothstep(0.34, 0.60, COLOR.g + (fine - 0.5) * 0.40 + (patchy - 0.5) * 0.30 + up * 0.06 + bark.a * 0.10);
	vec3 green = texture(moss_albedo, wpos.xz * 4.1 + wpos.y * 2.0).rgb;
	col = mix(col, green * mix(vec3(0.27, 0.29, 0.13), vec3(0.56, 0.58, 0.27), smoothstep(0.1, 0.5, green.g)) * mix(0.55, 1.1, fine), moss * 0.94);
	vec3 m = normal_from_rg(skin.rg, mix(1.0, 0.45, max(moss, mud * 0.8)));
	n = normalize(TANGENT * m.x + BINORMAL * m.y + n * m.z);
	NORMAL = n;
	float open = COLOR.a * COLOR.a * (1.0 - 0.45 * bark.a);
	ALBEDO = col * mix(0.42, 1.0, smoothstep(0.05, 0.75, COLOR.a));
	AO = open;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = mix(mix(skin.b, 0.96, moss), mix(0.38, 0.62, fine), mud * 0.85);
	SPECULAR = mix(0.32, 0.45, mud);
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
