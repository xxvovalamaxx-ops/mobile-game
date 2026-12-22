shader_type spatial;
render_mode cull_back;
// Props we modelled ourselves (tools/models). They carry UVs in metres and what
// a texture cannot know in the vertex colour: r how open the spot is, g how worn
// or mossy, b how far it swings in a draught, a its own shade among its kind.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_tex : source_color, hint_default_white, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float grey = 0.0;             // how much of the scan's own colour is lost
uniform float tex_size = 1.0;
uniform float normal_strength = 1.0;
uniform vec4 paint : source_color = vec4(1.0, 1.0, 1.0, 0.0);   // a coat over the texture; a = how much of it is left
uniform float stain = 0.5;
uniform vec3 moss_tint : source_color = vec3(0.42, 0.47, 0.28);
uniform float moss = 0.0;
uniform float rot = 0.0;              // cloth eaten away towards its edges
uniform float roughness = 0.9;
uniform float metallic = 0.0;
uniform float sway = 0.0;
uniform float stripes = 0.0;          // ticking
uniform vec4 soak : source_color = vec4(0.1, 0.06, 0.03, 0.0);   // what has dried into it where it is worn; a = how strongly
uniform float glow = 0.0;             // thin flesh: the torch comes a little way through it

varying vec3 wpos;
varying vec3 opos;      // so the marks on a thing go with it when it is pushed
varying float up;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	opos = VERTEX;
	float ph = wpos.x * 1.7 + wpos.z * 2.3;
	float swing = sin(TIME * 0.8 + ph) + 0.4 * sin(TIME * 1.9 + ph * 2.1 + wpos.y * 2.0);
	VERTEX.z += swing * COLOR.b * sway;
	up = normalize(mat3(MODEL_MATRIX) * NORMAL).y;
}


void fragment() {
	vec2 uv = UV / tex_size;
	vec2 broad = vec2(opos.x + opos.y * 0.6, opos.z - opos.y * 0.8);
	float n = texture(noise_tex, broad * 0.55).r;
	float fine = texture(noise_tex, UV * 2.6 + broad * 0.2).r;
	if (rot > 0.0) {
		// Cloth goes a thread at a time: the last of them cross the holes.
		vec2 thread = abs(sin(UV * 420.0));
		if (fine * 0.55 + n * 0.45 + 0.13 * max(thread.x, thread.y) < rot * COLOR.g - 0.04) {
			discard;
		}
	}
	vec3 col = texture(albedo_tex, uv).rgb;
	col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))), grey) * tint * mix(0.55, 1.45, COLOR.a);
	if (stripes > 0.0) {
		float s = abs(fract(UV.x * 14.0) - 0.5);
		col *= mix(vec3(1.0), vec3(0.5, 0.56, 0.66), smoothstep(0.2, 0.16, s) * stripes);
	}
	float rough = roughness;
	float metal = metallic;
	if (paint.a > 0.0) {
		float left = smoothstep(0.0, 0.05, fine * 0.55 + n * 0.45 - 0.69 + paint.a * 0.5 - COLOR.g * 0.2);
		col = mix(col, paint.rgb * (0.72 + 0.5 * fine), left);
		rough = mix(rough, 0.42, left);
		metal *= 1.0 - left;
	}
	col *= mix(1.0, 0.35 + 1.15 * n, stain);
	if (soak.a > 0.0) {
		float wet = COLOR.g + (n - 0.5) * 0.9;
		float ring = smoothstep(0.2, 0.34, wet) * (1.0 - 0.45 * smoothstep(0.36, 0.5, wet));      // darkest at its tide line
		col = mix(col, col * soak.rgb * 6.0, ring * soak.a);
	}
	float grown = smoothstep(0.62, 0.8, n * 0.45 + fine * 0.2 + max(up, 0.0) * 0.25 + COLOR.g * 0.35 + moss * 0.5 - 0.25) * step(0.001, moss);
	col = mix(col, texture(moss_tex, opos.xz * 1.5 + opos.y).rgb * moss_tint, grown);
	vec2 rg = (texture(normal_tex, uv).rg * 2.0 - 1.0) * normal_strength;
	vec3 face = NORMAL;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + face * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	if (dot(face, VIEW) < 0.0) {
		NORMAL = -NORMAL;     // the back of a sheet
	}
	// Deep between the branches it is dark even in the torch.
	ALBEDO = col * mix(0.3, 1.0, COLOR.r);
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.55;
	ROUGHNESS = mix(rough, 1.0, grown);
	METALLIC = metal;
	SPECULAR = 0.35;
	if (glow > 0.0) {
		float thin = 1.0 - abs(dot(NORMAL, VIEW));
		ALBEDO *= 1.0 + glow * thin * COLOR.r;
	}
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
