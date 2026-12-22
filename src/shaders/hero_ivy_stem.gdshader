shader_type spatial;
// Ivy stems: tapered tubes. Vertex colour is the bark, UV2 = (drop below the
// hold, phase) so they swing with their leaves.

#include "res://src/shaders/hero_ivy.gdshaderinc"

uniform sampler2D bark_tex : source_color, filter_linear_mipmap, repeat_enable;

varying vec3 bark;
varying vec3 day;

void vertex() {
	bark = COLOR.rgb;
	VERTEX += ivy_swing(UV2.x, UV2.y);
	vec3 plus;
	vec3 minus;
	vec3 tone;
	ivy_air((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, plus, minus, tone);
	day = tone * ivy_air_from(normalize(NORMAL), plus, minus);
}

void fragment() {
	float grain = dot(texture(bark_tex, UV * vec2(0.5, 0.35)).rgb, vec3(0.3, 0.59, 0.11));
	ALBEDO = bark * (0.45 + 3.2 * grain);
	ROUGHNESS = mix(0.85, 0.55, grain * 2.0);
	SPECULAR = 0.35;
	// Under the leaves it is darker than the air around them.
	IRRADIANCE = vec4(day * 0.6, light_levels.w);
}
