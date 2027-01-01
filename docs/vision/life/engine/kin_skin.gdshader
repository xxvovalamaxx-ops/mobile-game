shader_type spatial;
render_mode cull_disabled;
// Skin of what grew by itself. surface_tex: r = shut-in corners, g = roughness.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D color_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D surface_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.40, 0.375, 0.34);
uniform vec3 shade = vec3(0.50, 0.54, 0.60);

varying vec3 wpos;
varying float damp;
varying float wet;
varying float gleam;
varying vec3 skin_n;
varying float shut;

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 surf = texture(surface_tex, UV).rgb;
	vec2 rg = (texture(normal_tex, UV).rg * 2.0 - 1.0) * 1.45;
	vec3 face = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + face * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	shut = mix(0.35, 1.0, surf.r);
	vec3 paint = texture(color_tex, UV).rgb;
	// what is pale stays pale, what is marked goes deeper: old skin under one lamp
	paint = mix(vec3(dot(paint, vec3(0.3, 0.59, 0.11))), paint, 0.92);
	ALBEDO = paint * mix(vec3(0.62), vec3(1.12), smoothstep(0.05, 0.55, paint)) * tint * mix(0.5, 1.0, surf.r);
	ROUGHNESS = clamp(surf.g, 0.1, 1.0);
	damp = smoothstep(0.84, 0.62, surf.g);
	wet = smoothstep(0.52, 0.22, surf.g);
	gleam = mix(0.05, 0.2, smoothstep(0.8, 6.0, length(wpos - CAMERA_POSITION_WORLD)));
	skin_n = normalize(mix(NORMAL, face, 0.25));
	vec4 air = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	IRRADIANCE = vec4(air.rgb * shade * shut, air.a);
	RADIANCE = vec4(air.rgb * (0.12 + 0.88 * wet) * surf.r, air.a);
}

void light() {
	float d = dot(NORMAL, LIGHT);
	vec3 lamp = LIGHT_COLOR * ATTENUATION;
	lamp /= 1.0 + 0.20 * max(lamp.r, max(lamp.g, lamp.b));
	vec3 soft = vec3(0.34, 0.12, 0.07) * damp;
	vec3 lit = max((vec3(d) + soft) / (1.0 + soft), vec3(0.0));
	DIFFUSE_LIGHT += lamp * lit * mix(0.7, 1.0, shut) / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float a = ROUGHNESS * ROUGHNESS;
	float nh = max(dot(NORMAL, h), 0.0);
	float q = nh * nh * (a * a - 1.0) + 1.0;
	float vh = max(dot(VIEW, h), 0.1);
	float shine = min(0.045 * a * a / (PI * q * q * 4.0 * vh * vh * (ROUGHNESS + 0.5)), 0.8) * (0.30 + 0.70 * damp);
	nh = max(dot(skin_n, h), 0.0);
	q = nh * nh * (gleam * gleam - 1.0) + 1.0;
	shine += wet * min(0.040 * gleam * gleam / (PI * q * q * 2.6 * vh * vh), 2.0);
	SPECULAR_LIGHT += lamp * max(d, 0.0) * shine * shut;
}
