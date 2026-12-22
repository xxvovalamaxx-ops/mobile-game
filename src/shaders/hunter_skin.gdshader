shader_type spatial;
render_mode cull_back;
// The hunter: damp skin, wool and gown, with their own baked maps. The hanging
// cloth uses the same shader drawn from both sides (hunter_body.gd swaps the
// cull mode). surface_tex: r = shut-in corners, g = roughness, b = how thin the
// skin is. Vertex colour alpha: how loosely a point hangs (0 on the body).

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D color_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D surface_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint = vec3(0.50, 0.49, 0.47);    // pale next to these walls, never paper-white
uniform float relief = 1.15;
uniform vec3 drag = vec3(0.0);     // where loose cloth is blown by its own walking

varying vec3 wpos;
varying float thin;
varying float damp;

void vertex() {
	float loose = COLOR.a;
	float ph = VERTEX.x * 9.0 + VERTEX.z * 7.0;
	VERTEX += (drag + vec3(sin(TIME * 1.7 + ph), 0.0, cos(TIME * 1.3 + ph)) * 0.012) * loose * loose;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 surf = texture(surface_tex, UV).rgb;
	vec2 rg = (texture(normal_tex, UV).rg * 2.0 - 1.0) * relief;
	vec3 face = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + face * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = texture(color_tex, UV).rgb * tint;
	ROUGHNESS = clamp(surf.g, 0.08, 1.0);
	damp = smoothstep(0.85, 0.55, surf.g);          // skin; wool and cloth are dry
	SPECULAR = 0.5;
	thin = surf.b;
	vec4 air = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	IRRADIANCE = vec4(air.rgb * mix(0.35, 1.0, surf.r), air.a);
}

void light() {
	// Skin lets light in: it runs a little past the edge of the shadow, red last.
	float d = dot(NORMAL, LIGHT);
	// An arm's length from the torch it must still have a face: roll the lamp off.
	vec3 lamp = LIGHT_COLOR * ATTENUATION;
	lamp /= 1.0 + 0.055 * max(lamp.r, max(lamp.g, lamp.b));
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
	SPECULAR_LIGHT += lamp * max(d, 0.0) * min(shine, 1.5) * (0.35 + 0.65 * damp);
}
