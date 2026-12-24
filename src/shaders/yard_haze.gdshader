shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Where the wood ends the mist goes on: a wall of it all round, solid at the foot and gone at tree height, so
// that there is no edge of the world on the clearest day.

#include "res://src/shaders/open_sky.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 d = normalize(wpos - CAMERA_POSITION_WORLD);
	float drift = texture(noise_tex, vec2(atan(d.x, d.z) * 0.9, wpos.y * 0.03) + vec2(TIME * 0.0007, 0.0)).r;
	ALBEDO = mist_shine(d);
	float top = mix(0.10, 0.34, clamp(yard_air.x * 0.7, 0.0, 1.0)) * (0.65 + 0.7 * drift);
	ALPHA = smoothstep(top, top * 0.12, d.y) * mix(0.93, 1.0, smoothstep(0.02, -0.02, d.y));
}
