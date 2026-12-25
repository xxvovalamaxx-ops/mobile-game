shader_type spatial;
render_mode cull_disabled;
// Scanned plants. The cut-out lives in its own map, and everything above the
// root sways a little in the draught.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform sampler2D alpha_tex : hint_default_white, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float sway = 0.02;
uniform float sway_height = 0.4;    // object-space height that moves fully
uniform float roughness = 0.6;

varying vec4 daylight;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	daylight = mix(air_light_at(wp, wn), air_light_at(wp, -wn), 0.35);
	float lift = clamp(VERTEX.y / sway_height, 0.0, 1.5);
	lift *= lift;
	float ph = wp.x * 1.3 + wp.z * 1.7;
	float gust = 0.6 + 0.4 * sin(TIME * 0.23 + ph * 0.1);
	VERTEX.x += (sin(TIME * 1.1 + ph) + 0.4 * sin(TIME * 2.7 + ph * 2.3)) * sway * lift * gust;
	VERTEX.z += (cos(TIME * 0.83 + ph * 1.3) + 0.4 * sin(TIME * 3.1 + ph * 1.9)) * sway * lift * gust;
}

void fragment() {
	ALBEDO = texture(albedo_tex, UV).rgb * tint;
	ALPHA = texture(alpha_tex, UV).r;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	ROUGHNESS = roughness;
	SPECULAR = 0.35;
	IRRADIANCE = daylight;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
