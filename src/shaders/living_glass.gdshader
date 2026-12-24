shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_disabled;
// The apartment's window panes: nobody has washed them for fifty years. The exam room's glass
// (exam_glass.gdshader) for sheets cut by kitchen_form.Body: g is 1 on a broken edge, b its own number.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = wpos.xy + wpos.zy * vec2(1.0, 0.0);
	float n1 = texture(noise_tex, at * 1.3 + COLOR.b * 3.0).r;
	float n2 = texture(noise_tex, at * 9.0).r;
	float run = texture(noise_tex, vec2(at.x * 7.0, at.y * 0.4)).r * 0.7 + texture(noise_tex, vec2(at.x * 27.0, at.y * 1.5)).r * 0.3;
	// Dust on a pane is fine and even, thickest low down and in the corners; the rain drew runs through it. No clouds.
	float grain = texture(noise_tex, at * 31.0).r;
	float film = smoothstep(0.18, 1.0, n1 * 0.16 + n2 * 0.16 + grain * 0.22 + run * 0.62);
	film = clamp(film * (0.35 + 0.6 * COLOR.b) + 0.25 * smoothstep(0.35, 0.9, COLOR.g) - 0.35 * smoothstep(0.55, 0.68, run), 0.05, 0.8) * 0.62;
	float edge = smoothstep(0.90, 0.98, COLOR.g);
	float a = mix(film, 0.85, edge);
	vec3 n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	ALBEDO = mix(vec3(0.2, 0.185, 0.145), vec3(0.26, 0.34, 0.29), edge) * a;
	ALPHA = a;
	ROUGHNESS = mix(0.06, 0.55, film);
	SPECULAR = 0.5;
	IRRADIANCE = air_light_at(wpos, n);
}
