shader_type spatial;
render_mode cull_disabled;
// What grows out of the hunter: shelves, tendrils, teeth and the wet cleft.
// Its own maps. surface_tex: r = depth between the gills, g = roughness,
// b = how much light gets through. `quiver` shakes the thin rims.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D color_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D surface_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.50, 0.495, 0.47);
uniform float relief = 1.2;
uniform float quiver = 1.0;
uniform float spill = 0.0;            // the torch is on: at arm's length its beam passes under the face and comes back off his chest

varying vec3 wpos;
varying float thin;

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
	ALBEDO = texture(color_tex, UV).rgb * tint * mix(0.55, 1.0, surf.r);
	ROUGHNESS = clamp(surf.g, 0.07, 1.0);
	thin = surf.b * mix(0.5, 1.0, surf.r);
	vec4 air = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 world_n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	float near = smoothstep(1.15, 0.45, length(wpos - CAMERA_POSITION_WORLD));
	vec3 back = vec3(1.0, 0.80, 0.60) * (spill * near * (0.30 + 0.70 * clamp(0.45 * dot(NORMAL, VIEW) - 0.55 * world_n.y + 0.25, 0.0, 1.0)));
	IRRADIANCE = vec4((air.rgb + back) * mix(0.35, 1.0, surf.r), air.a);
}

void light() {
	float d = dot(NORMAL, LIGHT);
	vec3 lamp = LIGHT_COLOR * ATTENUATION;
	lamp /= 1.0 + 0.12 * max(lamp.r, max(lamp.g, lamp.b));
	// Flesh this thin is lit all through: softly past the shadow edge, and
	// orange from behind.
	vec3 soft = vec3(0.27, 0.18, 0.12) * thin;
	vec3 lit = max((vec3(d) + soft) / (1.0 + soft), vec3(0.0));
	vec3 through = vec3(1.0, 0.45, 0.20) * thin * (0.02 + 0.50 * max(-d, 0.0));
	DIFFUSE_LIGHT += lamp * (lit + through) / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float a = ROUGHNESS * ROUGHNESS;
	float nh = max(dot(NORMAL, h), 0.0);
	float q = nh * nh * (a * a - 1.0) + 1.0;
	float vh = max(dot(VIEW, h), 0.1);
	SPECULAR_LIGHT += lamp * max(d, 0.0) * min(0.040 * a * a / (PI * q * q * 4.0 * vh * vh * (ROUGHNESS + 0.5)), 1.2);
}
