shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
// Daylight falling through what is left of the skylight. A handful of long
// blades in one mesh; each turns about its own axis to face the eye, so the
// beam never shows its edge and never needs a volume.
// VERTEX: a point on the blade's axis. NORMAL: the axis, pointing up. UV: across
// and down the blade. UV2: width at this end, and how strong it is.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.7, 0.75, 0.66);
uniform float strength = 0.2;

global uniform vec4 light_levels;    // x: daylight, breathing with the clouds

varying float power;
varying float seed;

void vertex() {
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 to_eye = CAMERA_POSITION_WORLD - at;
	vec3 side = cross(NORMAL, to_eye);
	float off_axis = length(side) / max(length(to_eye), 0.001);
	at += side / max(length(side), 0.001) * (UV.x - 0.5) * UV2.x;
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	seed = fract(UV2.y * 7.31) * 9.0;
	// Looking straight up the beam there is nothing to see it against.
	power = UV2.y * strength * smoothstep(0.1, 0.5, off_axis) * mix(1.0, mix(1.0, light_levels.x / 6.0, light_levels.w), as_day);
}

void fragment() {
	float across = sin(clamp(UV.x, 0.0, 1.0) * 3.14159);
	float along = smoothstep(0.0, 0.1, UV.y) * smoothstep(1.0, 0.7, UV.y) * mix(1.0, 0.42, UV.y);
	// Dust hangs in sheets and drifts across the light.
	float dust = texture(noise_tex, vec2(UV.x * 0.35 + seed, UV.y * 0.5 - TIME * 0.008)).r;
	float fine = texture(noise_tex, vec2(UV.x * 1.3 - TIME * 0.005, UV.y * 1.7 + seed + TIME * 0.012)).r;
	float near = smoothstep(0.3, 1.8, length(VERTEX));
	ALBEDO = color * sky_left * mix(0.30, 1.0, as_day);
	ALPHA = power * across * across * along * near * (0.35 + 1.1 * dust * (0.55 + 0.9 * fine));
	if (real_sky > 0.5) {
		ALPHA = 0.0;      // no light stands in the air but the sun's and the moon's own (yard_beam.gdshader)
	}
}
