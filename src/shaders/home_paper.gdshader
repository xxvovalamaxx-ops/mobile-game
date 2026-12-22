shader_type spatial;
render_mode cull_disabled;
// Wallpaper that hangs off the wall (tools/models/bed_walls.py). UV is where on
// the wall it was, in metres, so its print runs on from what is still stuck there.
// Its back is brown, streaked with old paste.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D print_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform float roll = 0.53;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float mid = texture(noise_tex, UV * 1.15 + vec2(0.57, 0.23)).r;
	float fine = texture(noise_tex, UV * vec2(9.0, 1.6)).r;
	vec3 face = FRONT_FACING ? NORMAL : -NORMAL;
	vec3 print = texture(print_tex, UV / roll).rgb * vec3(0.80, 0.70, 0.54);
	vec3 back = mix(vec3(0.175, 0.118, 0.066), vec3(0.33, 0.25, 0.155), smoothstep(0.3, 0.7, fine * 0.6 + mid * 0.4));
	back *= mix(1.0, 0.62, smoothstep(0.52, 0.7, mid));
	ALBEDO = FRONT_FACING ? print : back;
	NORMAL = face;
	ROUGHNESS = 0.92;
	SPECULAR = 0.3;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(face, 0.0)).xyz);
}
