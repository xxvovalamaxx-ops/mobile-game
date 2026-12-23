shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Mist lying between the trees: a few wide sheets, thickest at knee height,
// torn by slow noise. Each fades out before you could walk into it.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.98, 0.97, 0.85);
uniform float strength = 0.5;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec2 p = vec2(wpos.x + wpos.z, wpos.y * 2.2);
	float n = texture(noise_tex, p * 0.021 + vec2(TIME * 0.0016, 0.0)).r * 0.65 + texture(noise_tex, p * 0.057 - vec2(TIME * 0.003, 0.1)).r * 0.35;
	float up = 1.0 - UV.y;
	float body = smoothstep(0.0, 0.2, up) * smoothstep(1.0, 0.25, up + (n - 0.5) * 0.7);
	float ends = smoothstep(0.0, 0.22, UV.x) * smoothstep(1.0, 0.78, UV.x);
	ALBEDO = color * vcol.rgb * sky_left * mix(0.20, 1.0, as_day);
	ALPHA = strength * vcol.a * body * ends * smoothstep(0.3, 0.62, n) * smoothstep(1.5, 5.0, length(VERTEX));
	if (real_sky > 0.5) {
		ALBEDO = mist_shine(normalize(wpos - CAMERA_POSITION_WORLD));
		ALPHA *= clamp(yard_air.x, 0.0, 1.6);
	}
}
