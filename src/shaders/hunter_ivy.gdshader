shader_type spatial;
render_mode cull_disabled;
// The ivy that has grown over the hunter: stems and leaves in one skinned mesh.
// UV: the 4 x 2 leaf atlas, or x < 0 for a bare stem. Vertex colour is the tint,
// its alpha how far that point stirs. See leaf.gdshader for the wall kind.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 drag = vec3(0.0);

varying vec4 daylight;

void vertex() {
	float loose = COLOR.a;
	float ph = VERTEX.x * 31.0 + VERTEX.y * 17.0;
	VERTEX += (drag * 0.5 + vec3(sin(TIME * 1.9 + ph), 0.6 * sin(TIME * 2.3 + ph), cos(TIME * 1.6 + ph)) * 0.004) * loose;
	vec3 wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	daylight = mix(air_light_at(wp, wn), air_light_at(wp, -wn), 0.4);
}

void fragment() {
	vec3 tint = COLOR.rgb;
	if (UV.x < -0.5) {
		ALBEDO = tint;
	} else {
		vec4 tex = texture(atlas, UV);
		if (tex.a < 0.5) {
			discard;
		}
		float lum = dot(tex.rgb, vec3(0.3, 0.59, 0.11));
		ALBEDO = mix(tint, tint * tex.rgb / max(lum, 0.04), 0.5) * (0.3 + 1.9 * lum);
	}
	ROUGHNESS = 0.6;
	SPECULAR = 0.3;
	IRRADIANCE = daylight;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
