shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// The torch's beam hanging in damp air: a cone that is brightest at the lens,
// thins with distance and has no edge you could point to.

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(1.0, 0.95, 0.85);
uniform float strength = 0.07;

varying float along;

void vertex() {
	along = UV.y;     // 0 at the lens, 1 at the far end
}

void fragment() {
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float body = smoothstep(0.0, 0.9, facing);
	float fade = pow(1.0 - along, 2.4) * smoothstep(0.0, 0.03, along);
	float haze = texture(noise_tex, vec2(UV.x * 1.0 + TIME * 0.011, along * 0.55 - TIME * 0.03)).r;
	float wisps = texture(noise_tex, vec2(UV.x * 2.0 - TIME * 0.017, along * 1.3 - TIME * 0.05)).r;
	ALBEDO = color * strength * body * fade * (0.45 + 0.8 * haze) * (0.6 + 0.6 * wisps);
}
