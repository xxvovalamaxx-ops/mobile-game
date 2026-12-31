shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
// Daylight hanging in the dusty air: under the skylight, through the boards.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.55, 0.7, 0.72);
uniform float strength = 0.1;
uniform float slats = 0.0;     // > 0: break the beam into that many blades

void fragment() {
	float side = sin(clamp(UV.x, 0.0, 1.0) * 3.14159);
	// UV.y runs from the source (0) to where the beam lands (1).
	float fall = mix(1.0, 0.3, UV.y) * smoothstep(0.0, 0.08, UV.y) * smoothstep(1.0, 0.75, UV.y);
	float drift = texture(noise_tex, UV * vec2(0.6, 0.25) + vec2(TIME * 0.006, TIME * 0.011)).r;
	float blades = slats > 0.0 ? smoothstep(0.25, 0.6, abs(sin(UV.x * 3.14159 * slats))) : 1.0;
	// Fade out when the camera is inside the beam so it never cuts the screen.
	float near = smoothstep(0.15, 1.2, length(VERTEX));
	ALBEDO = color * sky_left * mix(0.30, 1.0, as_day);
	// A sheet of light seen edge-on is a bright line; let it go instead.
	float facing = smoothstep(0.05, 0.5, abs(dot(normalize(NORMAL), normalize(VIEW))));
	ALPHA = strength * side * side * fall * (0.55 + 0.9 * drift) * blades * near * facing;
	if (real_sky > 0.5) {
		ALPHA = 0.0;      // no light stands in the air but the sun's and the moon's own (yard_beam.gdshader)
	}
}
