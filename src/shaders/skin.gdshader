shader_type spatial;
render_mode cull_back;
// Bare skin, for the hands the player sees all the time. Light does not stop at
// the surface: it goes round the edge of the shadow, reddest, and glows through
// where the flesh is thin. A few sums per lamp, no extra passes.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_disable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D orm_tex : hint_default_white, repeat_disable, filter_linear_mipmap;     // shade, roughness, how thin
uniform vec3 tone = vec3(1.0, 0.875, 0.79);         // what the cool air of the place takes out of skin
uniform float shade_amount = 1.0;       // the shade is baked for the grip on the torch
uniform vec3 around : source_color = vec3(0.26, 0.15, 0.11);
uniform vec3 through : source_color = vec3(0.36, 0.13, 0.07);

varying vec3 wpos;
varying float thin;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 orm = texture(orm_tex, UV).rgb;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = texture(albedo_tex, UV).rgb * tone;
	ROUGHNESS = orm.g;
	METALLIC = 0.0;
	SPECULAR = 0.36;
	AO = mix(1.0, orm.r, shade_amount);
	AO_LIGHT_AFFECT = 0.75;
	thin = orm.b;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 lit = clamp((nl + around) / ((1.0 + around) * (1.0 + around)), 0.0, 1.0);
	float behind = clamp(dot(VIEW, -normalize(LIGHT + NORMAL * 0.4)), 0.0, 1.0);
	lit += through * (thin * behind * behind * behind);
	DIFFUSE_LIGHT += lit * LIGHT_COLOR * ATTENUATION * 0.3183;
	// Two sheens: the matt skin, and a thin greasy film over it.
	vec3 h = normalize(LIGHT + VIEW);
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float lh = clamp(dot(LIGHT, h), 0.05, 1.0);
	float a = ROUGHNESS * ROUGHNESS;
	float b = max(a * 0.42, 0.13);
	float da = (nh * a * a - nh) * nh + 1.0;
	float db = (nh * b * b - nh) * nh + 1.0;
	float d = 0.80 * a * a / (da * da) + 0.20 * b * b / (db * db);
	float fresnel = 0.029 + 0.971 * exp2(-9.0 * lh);
	SPECULAR_LIGHT += LIGHT_COLOR * (ATTENUATION * clamp(nl, 0.0, 1.0) * d * 0.3183 * fresnel * 0.25 / (lh * lh));
}
