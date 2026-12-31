shader_type spatial;
render_mode cull_disabled;
// Ivy stems: tapered tubes. Vertex colour is the bark, UV2 = (drop below the
// hold, phase) so they swing with their leaves.

#include "res://src/shaders/hero_ivy.gdshaderinc"

uniform sampler2D bark_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D bark_normal : hint_normal, filter_linear_mipmap, repeat_enable;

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
	// One turn of the stem is a few centimetres of a real trunk's bark: the
	// cracks come out as the fine grain of old ivy wood.
	vec2 at = UV * vec2(0.22, 0.16);
	float grain = dot(texture(bark_tex, at).rgb, vec3(0.3, 0.59, 0.11));
	ALBEDO = bark * (0.30 + 4.4 * grain);
	NORMAL_MAP = texture(bark_normal, at).rgb;
	NORMAL_MAP_DEPTH = 0.9;
	ROUGHNESS = 0.78;
	SPECULAR = 0.3;
	// Under the leaves it is darker than the air around them.
	IRRADIANCE = vec4(day * 0.6, max(light_levels.w, street));
}
