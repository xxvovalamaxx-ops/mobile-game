shader_type spatial;
// The kitchen's own models (tools/models/kitchen_*.py): one baked atlas per set for
// what is where, and a scan laid over it in true metres (UV2) for the last half
// millimetre, which no atlas can hold when you put your face to it.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D detail_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D detail_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float detail_size = 0.2;        // metres to one repeat of the scan
uniform float detail_mean = 0.2;        // how bright the scan is on average, so only its pattern is kept
uniform float detail_colour = 0.35;
uniform float detail_bump = 0.6;
uniform bool detail_turn = false;       // the scan's grain lies down, ours stands up
uniform vec3 tint : source_color = vec3(1.0);
uniform float rough_scale = 1.0;
uniform vec4 pools[2];                  // standing water on this floor: x, z, radii (0 = none). What lies in it or near it is wet through

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// A tile, or a plate of paint, can bring its own dirt in the vertex colour.
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 col = texture(albedo_tex, UV).rgb * tint;
	vec3 arm = texture(arm_tex, UV).rgb;
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
	vec2 at = (detail_turn ? UV2.yx : UV2) / detail_size;
	float near = 1.0 - smoothstep(0.35, 1.0, length(fwidth(at)) * 40.0);
	float lum = dot(texture(detail_albedo, at).rgb, vec3(0.3, 0.59, 0.11)) / detail_mean;
	vec2 fine = texture(detail_normal, at).rg * 2.0 - 1.0;
	fine = detail_turn ? fine.yx : fine;
	col *= mix(1.0, clamp(lum, 0.3, 2.0), detail_colour * near);
	rg += fine * detail_bump * near;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.06)));
	// Vertex alpha below 1: it stands in water, or has just come out of it.
	float wet = 1.0 - vcol.a;
	float soaked = soaked_by(pools[0], pools[1], wpos, (lum - 1.0) * 0.10 + (arm.r - 0.8) * 0.2);
	ALBEDO = col * vcol.rgb * mix(1.0, 0.5, wet) * mix(vec3(1.0), SOAKED, soaked * (1.0 - wet * 0.6));
	ROUGHNESS = clamp(mix(arm.g * rough_scale + (lum - 1.0) * 0.06 * near, 0.11, wet * 0.85), 0.06, 1.0);
	ROUGHNESS = mix(ROUGHNESS, 0.36, soaked * (1.0 - wet));
	METALLIC = arm.b;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.55;
	SPECULAR = 0.45;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
