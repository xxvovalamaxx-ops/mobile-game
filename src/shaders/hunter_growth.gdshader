shader_type spatial;
render_mode cull_disabled;
// What grows out of the hunter: shelves, tendrils, teeth and the wet cleft.
// Its own maps. surface_tex: r = depth between the gills, g = roughness,
// b = how much light gets through. `quiver` shakes the thin rims.
// In the light that is merely there it is a dark, cold thing; the orange is the torch's.
// Over the flesh lies a film of its own (no engine clearcoat): sharp, thin, wet only in patches.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D color_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D surface_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.285, 0.305, 0.305);
uniform float bled = 0.38;            // wet, dead growth has lost part of its colour
uniform vec3 shade = vec3(0.36, 0.43, 0.52);      // what daylight leaves of it: less of the warm end
uniform float film = 1.0;
uniform float relief = 1.2;
uniform float quiver = 1.0;
uniform float spill = 0.0;            // the torch is on: at arm's length its beam passes under the face and comes back off his chest

varying vec3 wpos;
varying float thin;
varying float wet;
varying float gleam;
varying vec3 skin_n;

void vertex() {
	float ph = dot(VERTEX, vec3(61.0, 47.0, 53.0));
	VERTEX += NORMAL * sin(TIME * 9.0 + ph) * sin(TIME * 2.3 + ph * 0.31) * 0.0007 * quiver;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 surf = texture(surface_tex, UV).rgb;
	vec2 rg = (texture(normal_tex, UV).rg * 2.0 - 1.0) * relief;
	vec3 face = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + face * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	vec3 skin = texture(color_tex, UV).rgb;
	skin = mix(skin, vec3(dot(skin, vec3(0.30, 0.59, 0.11))), bled);
	ALBEDO = skin * tint * mix(0.62, 1.0, surf.r);
	ROUGHNESS = clamp(surf.g, 0.07, 1.0);
	thin = surf.b * mix(0.5, 1.0, surf.r);
	float away = length(wpos - CAMERA_POSITION_WORLD);
	wet = smoothstep(0.50, 0.17, surf.g) * film;
	gleam = mix(0.030, 0.17, smoothstep(0.8, 6.0, away));      // wider far off, or it would sparkle
	skin_n = normalize(mix(NORMAL, face, 0.40));
	vec4 air = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 world_n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	float near = smoothstep(1.15, 0.45, away);
	vec3 back = vec3(1.0, 0.80, 0.60) * (spill * near * (0.30 + 0.70 * clamp(0.45 * dot(NORMAL, VIEW) - 0.55 * world_n.y + 0.25, 0.0, 1.0)));
	// Seen against a window or the hole in the roof its thin edges take the light in and go warm.
	float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 rim = vec3(1.5, 0.85, 0.48) * (thin * edge * edge * edge);
	IRRADIANCE = vec4((air.rgb * (shade + rim) + back) * mix(0.28, 1.0, surf.r), air.a);
	RADIANCE = vec4(air.rgb * (0.15 + 0.85 * wet) * surf.r, air.a);
}

void light() {
	float d = dot(NORMAL, LIGHT);
	vec3 lamp = LIGHT_COLOR * ATTENUATION;
	lamp /= 1.0 + 0.18 * max(lamp.r, max(lamp.g, lamp.b));
	// Flesh this thin is lit all through: softly past the shadow edge, and
	// warm from behind, at the thin rims only.
	vec3 soft = vec3(0.21, 0.16, 0.12) * thin;
	vec3 lit = max((vec3(d) + soft) / (1.0 + soft), vec3(0.0));
	float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 through = vec3(0.86, 0.42, 0.22) * thin * (0.50 * max(-d, 0.0) + 0.34 * edge * edge * edge);
	DIFFUSE_LIGHT += lamp * (lit + through) / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float a = ROUGHNESS * ROUGHNESS;
	float nh = max(dot(NORMAL, h), 0.0);
	float q = nh * nh * (a * a - 1.0) + 1.0;
	float vh = max(dot(VIEW, h), 0.1);
	float shine = min(0.040 * a * a / (PI * q * q * 4.0 * vh * vh * (ROUGHNESS + 0.5)), 0.8);
	nh = max(dot(skin_n, h), 0.0);
	q = nh * nh * (gleam * gleam - 1.0) + 1.0;
	shine += wet * min(0.040 * gleam * gleam / (PI * q * q * 2.6 * vh * vh), 2.4);
	SPECULAR_LIGHT += lamp * max(d, 0.0) * shine;
}
