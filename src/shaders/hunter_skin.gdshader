shader_type spatial;
render_mode cull_back;
// The hunter's skin, wounds and jeans, with their own baked maps. The jeans use
// the same shader drawn from both sides (hunter_body.gd swaps the cull mode).
// surface_tex: r = shut-in corners, g = roughness, b = how thin the skin is.
// Skin carries a wet film of its own over the rest, in patches; cloth does not.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D color_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D surface_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.33, 0.325, 0.31);
uniform vec3 shade = vec3(0.44, 0.48, 0.54);      // what daylight leaves of it
uniform float relief = 1.15;

varying vec3 wpos;
varying float thin;
varying float damp;
varying float wet;
varying float gleam;
varying vec3 skin_n;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 surf = texture(surface_tex, UV).rgb;
	vec2 rg = (texture(normal_tex, UV).rg * 2.0 - 1.0) * relief;
	vec3 face = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + face * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = texture(color_tex, UV).rgb * tint;
	ROUGHNESS = clamp(surf.g, 0.08, 1.0);
	damp = smoothstep(0.85, 0.55, surf.g);          // skin; cloth and crust are dry
	SPECULAR = 0.5;
	thin = surf.b;
	wet = smoothstep(0.52, 0.20, surf.g);
	gleam = mix(0.035, 0.18, smoothstep(0.8, 6.0, length(wpos - CAMERA_POSITION_WORLD)));
	skin_n = normalize(mix(NORMAL, face, 0.30));
	vec4 air = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	IRRADIANCE = vec4(air.rgb * shade * mix(0.25, 1.0, surf.r), air.a);
	RADIANCE = vec4(air.rgb * (0.12 + 0.88 * wet) * surf.r, air.a);
}

void light() {
	// Skin lets light in: it runs a little past the edge of the shadow, red last.
	float d = dot(NORMAL, LIGHT);
	// An arm's length from the torch it must still have a face: roll the lamp off.
	vec3 lamp = LIGHT_COLOR * ATTENUATION;
	lamp /= 1.0 + 0.20 * max(lamp.r, max(lamp.g, lamp.b));
	vec3 soft = vec3(0.30, 0.11, 0.07) * damp;
	vec3 lit = max((vec3(d) + soft) / (1.0 + soft), vec3(0.0));
	// Where it is as thin as an ear, a lamp behind it glows through.
	vec3 through = vec3(0.95, 0.20, 0.08) * thin * (0.08 + 0.6 * max(-d, 0.0));
	DIFFUSE_LIGHT += lamp * (lit + through) / PI;
	// One highlight, and only where it is damp.
	vec3 h = normalize(LIGHT + VIEW);
	float a = ROUGHNESS * ROUGHNESS;
	float nh = max(dot(NORMAL, h), 0.0);
	float q = nh * nh * (a * a - 1.0) + 1.0;
	float vh = max(dot(VIEW, h), 0.1);
	float shine = 0.045 * a * a / (PI * q * q * 4.0 * vh * vh * (ROUGHNESS + 0.5));
	shine = min(shine, 0.8) * (0.30 + 0.70 * damp);
	nh = max(dot(skin_n, h), 0.0);
	q = nh * nh * (gleam * gleam - 1.0) + 1.0;
	shine += wet * min(0.040 * gleam * gleam / (PI * q * q * 2.6 * vh * vh), 2.2);
	SPECULAR_LIGHT += lamp * max(d, 0.0) * shine;
}
